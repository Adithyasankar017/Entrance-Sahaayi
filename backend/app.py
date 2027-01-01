import sys
import os
import re
import json
import uuid
import shutil
from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Query, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse, Response
import hashlib
from datetime import datetime, timezone
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

from rag_engine import RAGSystem
from gemini_synthesizer import is_gemini_configured
from database import DatabaseManager
from email_service import is_smtp_configured, send_password_reset_email
from college_predictor import get_predictor_metadata, predict_colleges, load_college_cutoffs
from rank_predictor import get_rank_predictor_metadata, predict_rank, load_allotment_rank_stats
from allotment_parser import rebuild_allotment_data
from live_news_service import (
    fetch_live_exam_updates,
    get_sync_metadata,
    start_background_live_sync,
    load_news_file,
    save_news_file,
    localize_news_item
)

app = FastAPI(
    title="Entrance Sahaayi API",
    description="AI-Based Career Guidance Chatbot with Strict RAG Grounding & User Profile Session History",
    version="2.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = os.path.join(os.path.dirname(BASE_DIR), "data")
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend")
NEWS_FILE = os.path.join(DATA_DIR, "news_calendar.json")

def load_news_data() -> List[Dict[str, Any]]:
    return load_news_file()

def save_news_data(data: List[Dict[str, Any]]):
    save_news_file(data)

rag = RAGSystem(data_dir=DATA_DIR)
db = DatabaseManager()
ADMIN_PASSCODE = os.environ.get("ADMIN_SETUP_KEY", "admin123")
TEAM_ROLES = {"Owner", "Editor"}

# -------------------------------------------------------------
# Request & Response Models
# -------------------------------------------------------------
class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: str
    role: Optional[str] = "Student"
    profile: Optional[Dict[str, Any]] = {}

class LoginRequest(BaseModel):
    email: str
    password: str

class ForgotPasswordRequest(BaseModel):
    email: str

class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    new_password: str

class UpdateProfileRequest(BaseModel):
    stream: Optional[str] = None
    class12_marks: Optional[float] = None
    physics: Optional[float] = None
    math: Optional[float] = None
    bio: Optional[float] = None
    interests: Optional[List[str]] = None
    budget: Optional[str] = None

class UpdateAccountRequest(BaseModel):
    full_name: Optional[str] = None
    username: Optional[str] = None
    email: Optional[str] = None
    stream: Optional[str] = None

class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str

class DeleteAccountRequest(BaseModel):
    password: str

class CreateSessionRequest(BaseModel):
    title: Optional[str] = "New Topic"
    persona: Optional[str] = "Student"
    exam_context: Optional[str] = None
    language: Optional[str] = "en-IN"

class RenameSessionRequest(BaseModel):
    title: str

class ChatRequest(BaseModel):
    query: str
    persona: Optional[str] = "Student"
    exam_context: Optional[str] = None
    language: Optional[str] = "en-IN"
    session_id: Optional[str] = None

class ProfileRequest(BaseModel):
    stream: str
    class12_marks: float
    physics: Optional[float] = 0.0
    math: Optional[float] = 0.0
    bio: Optional[float] = 0.0
    interests: Optional[List[str]] = []
    budget: Optional[str] = "Govt / Merit"

class FAQRequest(BaseModel):
    question: str
    answer: str
    category: Optional[str] = "General"
    target: Optional[str] = "Both"

class NewsRequest(BaseModel):
    title: str
    exam: str
    category: Optional[str] = "General"
    date: Optional[str] = None
    deadline_date: Optional[str] = None
    summary: str
    urgent: Optional[bool] = False
    link: Optional[str] = None
    parent_tip: Optional[str] = None

class VideoRequest(BaseModel):
    title: str
    exam: str
    stream: str
    language: Optional[str] = "en-IN"
    video_url: Optional[str] = "/static/videos/placeholder.mp4"
    duration: Optional[str] = "10 mins"
    summary: str
    tags: Optional[List[str]] = []

class CollegePredictorRequest(BaseModel):
    exam: str
    rank: int
    category: Optional[str] = "General"
    branch: Optional[str] = "All"
    college_type: Optional[str] = "All"
    domicile: Optional[str] = "All"
    gender: Optional[str] = "Gender-Neutral"

class SavePreferencesRequest(BaseModel):
    preferences: List[Dict[str, Any]]
    last_query: Optional[Dict[str, Any]] = None

class RankPredictorRequest(BaseModel):
    exam: str
    score: float
    difficulty: Optional[str] = "moderate"
    board_pcm_pct: Optional[float] = None
    category: Optional[str] = "General"

class CompareCollegesRequest(BaseModel):
    college_ids: List[str]

class SetupOwnerRequest(BaseModel):
    setup_key: str
    username: str
    email: str
    full_name: str
    password: str

class CreateTeamMemberRequest(BaseModel):
    username: str
    email: str
    full_name: str
    password: str
    role: Optional[str] = "Editor"

class UpdateTeamMemberRequest(BaseModel):
    role: Optional[str] = None
    is_active: Optional[bool] = None
    full_name: Optional[str] = None

VIDEO_EXTENSIONS = {".mp4", ".webm", ".ogg", ".mov"}

# -------------------------------------------------------------
# Auth & Security Helpers
# -------------------------------------------------------------
def verify_admin(
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if current_user and current_user.get("role") in TEAM_ROLES and current_user.get("is_active", True):
        return current_user
    if isinstance(x_admin_key, str) and x_admin_key == ADMIN_PASSCODE:
        return {"role": "Owner", "via_legacy_key": True}
    raise HTTPException(
        status_code=403,
        detail="Team authorization (Owner or Editor login) required for Knowledge Base modification."
    )

def require_owner(
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
) -> Dict[str, Any]:
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Owner authentication required. Please log in.")
    if current_user.get("role") != "Owner":
        raise HTTPException(status_code=403, detail="Full Owner access required. Editors have limited content-only access.")
    return current_user

def get_current_user(x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)) -> Optional[Dict[str, Any]]:
    token = x_user_token if isinstance(x_user_token, str) else None
    if not token and authorization and isinstance(authorization, str) and authorization.startswith("Bearer "):
        token = authorization.split("Bearer ")[1].strip()
    if not token or not isinstance(token, str):
        return None
    return db.get_user_by_token(token)

def require_current_user(x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)) -> Dict[str, Any]:
    user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required. Please log in.")
    return user

@app.get("/api/health")
def health_check():
    return {
        "status": "online",
        "app_name": "Entrance Sahaayi v2.0",
        "gemini_enabled": is_gemini_configured(),
        "vector_stats": rag.get_stats()
    }

# -------------------------------------------------------------
# User Profile & Authentication Endpoints
# -------------------------------------------------------------
@app.post("/api/auth/register")
def register_user(req: RegisterRequest):
    try:
        user = db.register_user(
            email=req.email,
            password=req.password,
            full_name=req.full_name,
            role=req.role or "Student",
            profile_data=req.profile
        )
        return {"message": "Account created successfully!", "user": user}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")

@app.post("/api/auth/login")
def login_user(req: LoginRequest):
    try:
        user = db.authenticate_user(email=req.email, password=req.password)
        return {"message": "Logged in successfully!", "user": user}
    except ValueError as e:
        raise HTTPException(status_code=401, detail=str(e))

@app.post("/api/auth/forgot-password")
def forgot_password(req: ForgotPasswordRequest):
    identifier = (req.email or "").strip().lower()
    if not identifier or len(identifier) < 3:
        raise HTTPException(status_code=400, detail="Please enter your registered email address or username.")

    email_configured = is_smtp_configured()
    reset_info = db.create_password_reset_code(email=identifier, ttl_seconds=900)

    if reset_info:
        try:
            send_password_reset_email(
                to_email=reset_info["email"],
                full_name=reset_info["full_name"],
                code=reset_info["code"],
                expires_in_minutes=reset_info["expires_in_minutes"]
            )
        except Exception as e:
            db.invalidate_reset_codes(reset_info["email"])
            print(f"[EmailService Error] Failed to send reset email: {e}")
            raise HTTPException(
                status_code=500,
                detail="Unable to send the verification email right now. Please check email server settings or try again later."
            )

    if not email_configured:
        return {
            "message": "Email delivery is not configured on this server yet. Please configure SMTP settings in .env so verification emails can be sent.",
            "email_configured": False
        }

    return {
        "message": "If an account exists for that email address, a 6-digit verification code has been sent. Please check your inbox (and spam folder).",
        "email_configured": True
    }

@app.post("/api/auth/reset-password")
def reset_password(req: ResetPasswordRequest):
    try:
        db.reset_password_with_code(
            email=req.email,
            code=req.code,
            new_password=req.new_password
        )
        return {"message": "Password changed successfully! Please log in with your new password."}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/auth/me")
def get_me(user: Dict[str, Any] = Depends(require_current_user) if 'Depends' in globals() else None, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return {"user": current_user}

@app.put("/api/auth/profile")
def update_profile(req: UpdateProfileRequest, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    
    update_data = {k: v for k, v in req.dict().items() if v is not None}
    updated_profile = db.update_user_profile(current_user["id"], update_data)
    return {"message": "Profile updated successfully!", "profile": updated_profile}

@app.put("/api/auth/account")
def update_account(req: UpdateAccountRequest, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        updated_user = db.update_user_account(
            user_id=current_user["id"],
            full_name=req.full_name,
            username=req.username,
            email=req.email,
            stream=req.stream,
        )
        return {"message": "Profile details updated successfully!", "user": updated_user}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/auth/change-password")
def change_password(req: ChangePasswordRequest, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        updated_user = db.change_user_password(
            user_id=current_user["id"],
            current_password=req.current_password,
            new_password=req.new_password,
        )
        return {"message": "Password changed successfully!", "user": updated_user}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/auth/account")
def delete_account(req: DeleteAccountRequest, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        db.delete_user_account(user_id=current_user["id"], password=req.password)
        return {"message": "Your profile and all saved data have been permanently deleted."}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/auth/my-documents")
def get_my_documents(x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    docs = db.get_user_uploaded_documents(current_user["id"])
    payload: Dict[str, Any] = {
        "documents": docs,
        "storage_policy": "Only extracted marks and text are stored. Raw uploaded marksheet files are deleted immediately after processing.",
    }
    if current_user.get("role") in TEAM_ROLES:
        payload["kb_documents"] = rag.get_stats().get("document_details", [])
    return payload

@app.delete("/api/auth/my-documents/{doc_id}")
def delete_my_document(doc_id: str, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        updated_profile = db.remove_user_uploaded_document(current_user["id"], doc_id)
        remaining_docs = db.get_user_uploaded_documents(current_user["id"])
        return {
            "message": "Saved document record removed from your profile.",
            "documents": remaining_docs,
            "profile": updated_profile,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

# -------------------------------------------------------------
# ChatGPT / Gemini Style Chat Sessions & History Endpoints
# -------------------------------------------------------------
@app.get("/api/chat/sessions")
def list_user_sessions(x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        return {"sessions": []}
    sessions = db.get_user_chat_sessions(current_user["id"])
    return {"sessions": sessions}

@app.post("/api/chat/sessions")
def create_session(req: CreateSessionRequest, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required to save chat history.")
    
    session = db.create_chat_session(
        user_id=current_user["id"],
        title=req.title or "New Topic",
        persona=req.persona or current_user["role"],
        exam_context=req.exam_context,
        language=req.language or "en-IN"
    )
    return {"session": session}

@app.get("/api/chat/sessions/{session_id}")
def get_session_details(session_id: str, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    
    session = db.get_chat_session(session_id, current_user["id"])
    if not session:
        raise HTTPException(status_code=404, detail="Topic session not found.")
    return {"session": session}

@app.put("/api/chat/sessions/{session_id}")
def rename_session(session_id: str, req: RenameSessionRequest, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    
    success = db.rename_chat_session(session_id, current_user["id"], req.title)
    if not success:
        raise HTTPException(status_code=400, detail="Failed to rename session.")
    return {"message": "Session renamed successfully!"}

@app.delete("/api/chat/sessions/{session_id}")
def delete_session(session_id: str, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    
    success = db.delete_chat_session(session_id, current_user["id"])
    if not success:
        raise HTTPException(status_code=404, detail="Session not found.")
    return {"message": "Session deleted successfully!"}

# -------------------------------------------------------------
# Main Chat Endpoint with History & Grounding Integration
# -------------------------------------------------------------
@app.post("/api/chat")
def chat_endpoint(req: ChatRequest, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    if not req.query or not req.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
    
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    session_id = req.session_id
    history = []
    
    # If user is logged in, handle conversation session & history
    if current_user:
        if session_id:
            session_data = db.get_chat_session(session_id, current_user["id"])
            if session_data:
                history = session_data.get("messages", [])
        else:
            # Auto-create session if user is logged in but hasn't specified one
            new_title = req.query[:35] + "..." if len(req.query) > 35 else req.query
            new_sess = db.create_chat_session(
                user_id=current_user["id"],
                title=new_title,
                persona=req.persona or current_user["role"],
                exam_context=req.exam_context,
                language=req.language or "en-IN"
            )
            session_id = new_sess["id"]
    
    # RAG Query Execution with conversational history & logged-in user marksheet context
    result = rag.query(
        user_query=req.query,
        persona=req.persona or (current_user["role"] if current_user else "Student"),
        exam_context=req.exam_context,
        language=req.language or "en-IN",
        history=history,
        user_profile=current_user.get("profile") if current_user else None
    )
    
    # Persist user question and bot answer to database if logged in
    if current_user and session_id:
        db.add_chat_message(
            session_id=session_id,
            user_id=current_user["id"],
            sender="user",
            content=req.query
        )
        db.add_chat_message(
            session_id=session_id,
            user_id=current_user["id"],
            sender="bot",
            content=result["answer"],
            sources=result.get("sources", []),
            confidence=result.get("confidence", 0.0),
            is_faq=result.get("is_faq_short_circuit", False)
        )
        # Fetch updated session data (with title if auto-updated)
        updated_session = db.get_chat_session(session_id, current_user["id"])
        result["session_id"] = session_id
        if updated_session:
            result["session_title"] = updated_session["title"]
            
    return result


# -------------------------------------------------------------
# Regional Text-to-Speech (TTS) Engine for Natural Spoken Audio
# -------------------------------------------------------------
TTS_CACHE_DIR = os.path.join(DATA_DIR, "tts_cache")
os.makedirs(TTS_CACHE_DIR, exist_ok=True)

@app.get("/api/tts")
def text_to_speech(text: str, lang: Optional[str] = "en"):
    if not text or not text.strip():
        raise HTTPException(status_code=400, detail="Text parameter required.")
    
    clean_text = text.strip()
    # Normalize language: if contains Malayalam Unicode or lang='ml', use 'ml'
    is_ml = any('\u0d00' <= ch <= '\u0d7f' for ch in clean_text) or "ml" in (lang or "").lower()
    is_hi = any('\u0900' <= ch <= '\u097f' for ch in clean_text) or "hi" in (lang or "").lower()
    is_ta = any('\u0b80' <= ch <= '\u0bff' for ch in clean_text) or "ta" in (lang or "").lower()
    is_te = any('\u0c00' <= ch <= '\u0c7f' for ch in clean_text) or "te" in (lang or "").lower()

    if is_ml:
        tts_lang = "ml"
    elif is_hi:
        tts_lang = "hi"
    elif is_ta:
        tts_lang = "ta"
    elif is_te:
        tts_lang = "te"
    else:
        tts_lang = "en"

    # Clean markdown, bullets, emojis, and symbols so speech is crystal clear
    clean_speech = re.sub(r'[*#_`>~•\-]', '', clean_text)
    clean_speech = re.sub(r'[\U00010000-\U0010ffff]', '', clean_speech)
    clean_speech = re.sub(r'\s+', ' ', clean_speech).strip()

    # Truncate to first 450 characters for fast audio delivery
    speech_snippet = clean_speech[:450]

    cache_hash = hashlib.md5(f"{speech_snippet}_{tts_lang}".encode("utf-8")).hexdigest()
    cache_path = os.path.join(TTS_CACHE_DIR, f"{cache_hash}.mp3")

    if not os.path.exists(cache_path):
        try:
            from gtts import gTTS
            tts = gTTS(text=speech_snippet, lang=tts_lang, slow=False)
            tts.save(cache_path)
        except Exception as e:
            print(f"[TTS Error] {e}")
            raise HTTPException(status_code=500, detail="TTS generation failed.")

    with open(cache_path, "rb") as f:
        audio_bytes = f.read()

    return Response(content=audio_bytes, media_type="audio/mpeg")


@app.post("/api/analyze-profile")
def analyze_profile(req: ProfileRequest, x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    result = rag.analyze_student_profile(
        stream=req.stream,
        class12_marks=req.class12_marks,
        physics=req.physics or 0.0,
        math=req.math or 0.0,
        bio=req.bio or 0.0,
        interests=req.interests or [],
        budget=req.budget or "Govt / Merit"
    )
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if current_user:
        now_iso = datetime.now(timezone.utc).isoformat()
        profile_update = {
            "stream": req.stream,
            "class12_marks": req.class12_marks,
            "physics": req.physics if req.physics else None,
            "chemistry": None,
            "math": req.math if req.math else None,
            "bio": req.bio if req.bio else None,
            "interests": req.interests or [],
            "budget": req.budget or "Govt / Merit",
            "marksheet_saved": True,
            "source_type": "manual_entry",
            "marksheet_filename": "Manual Profile Entry",
            "marksheet_uploaded_at": now_iso,
            "marksheet_snippet": "",
            "marksheet_text": "",
            "recommendations": result.get("recommendations", [])
        }
        doc_record = {
            "id": f"doc_{uuid.uuid4().hex[:10]}",
            "filename": "Manual Profile Entry",
            "uploaded_at": now_iso,
            "source_type": "manual_entry",
            "stream": req.stream,
            "class12_marks": req.class12_marks,
            "physics": req.physics if req.physics else None,
            "chemistry": None,
            "math": req.math if req.math else None,
            "bio": req.bio if req.bio else None,
            "snippet": "",
            "text": "",
            "interests": req.interests or [],
            "budget": req.budget or "Govt / Merit",
        }
        updated_profile = db.add_uploaded_document_record(current_user["id"], doc_record, profile_update)
        result["saved_to_profile"] = True
        result["profile"] = updated_profile
    else:
        result["saved_to_profile"] = False
    return result

@app.post("/api/upload-marksheet")
async def upload_marksheet(
    file: UploadFile = File(...),
    interests: Optional[str] = Form(""),
    budget: Optional[str] = Form("Govt / Merit"),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None)
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected.")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".pdf", ".txt", ".md", ".jpg", ".jpeg", ".png"]:
        raise HTTPException(status_code=400, detail="Only PDF, TXT, MD, JPG, JPEG, or PNG marksheets are supported.")

    temp_dir = os.path.join(DATA_DIR, "temp_marksheets")
    os.makedirs(temp_dir, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex[:8]}_{os.path.basename(file.filename)}"
    temp_path = os.path.join(temp_dir, safe_name)
    try:
        with open(temp_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        interests_list = [i.strip() for i in interests.split(",") if i.strip()]
        result = rag.parse_and_analyze_marksheet(temp_path, interests=interests_list, budget=budget)
        
        # Always delete the raw uploaded file immediately after extracting marks & text
        if os.path.exists(temp_path):
            os.remove(temp_path)

        current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
        if current_user:
            extracted_marks = result.get("extracted_marks", {})
            now_iso = datetime.now(timezone.utc).isoformat()
            clean_filename = os.path.basename(file.filename)
            profile_update = {
                "stream": result.get("detected_stream"),
                "class12_marks": result.get("detected_percentage"),
                "physics": extracted_marks.get("physics"),
                "chemistry": extracted_marks.get("chemistry"),
                "math": extracted_marks.get("math"),
                "bio": extracted_marks.get("bio"),
                "interests": interests_list,
                "budget": budget,
                "marksheet_saved": True,
                "source_type": "marksheet_upload",
                "marksheet_filename": clean_filename,
                "marksheet_uploaded_at": now_iso,
                "marksheet_snippet": result.get("extracted_snippet", ""),
                "marksheet_text": result.get("extracted_text", ""),
                "recommendations": result.get("recommendations", [])
            }
            doc_record = {
                "id": f"doc_{uuid.uuid4().hex[:10]}",
                "filename": clean_filename,
                "uploaded_at": now_iso,
                "source_type": "marksheet_upload",
                "stream": result.get("detected_stream"),
                "class12_marks": result.get("detected_percentage"),
                "physics": extracted_marks.get("physics"),
                "chemistry": extracted_marks.get("chemistry"),
                "math": extracted_marks.get("math"),
                "bio": extracted_marks.get("bio"),
                "snippet": result.get("extracted_snippet", ""),
                "text": (result.get("extracted_text") or "")[:4000],
                "interests": interests_list,
                "budget": budget,
            }
            updated_profile = db.add_uploaded_document_record(current_user["id"], doc_record, profile_update)
            result["saved_to_profile"] = True
            result["profile"] = updated_profile
        else:
            result["saved_to_profile"] = False
            
        return result
    except ValueError as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise HTTPException(status_code=500, detail=f"Failed to analyze marksheet file: {str(e)}")

@app.delete("/api/profile/marksheet")
def clear_saved_marksheet(x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    updated_profile = db.clear_user_marksheet(current_user["id"])
    return {"message": "Saved marksheet data cleared from profile.", "profile": updated_profile}

# -------------------------------------------------------------
# Team Access Management Endpoints (Owner Setup + Limited Editors)
# -------------------------------------------------------------
@app.get("/api/admin/setup-status")
def admin_setup_status():
    return {"has_owner": db.has_owner_account()}

@app.post("/api/admin/setup-owner")
def setup_owner_account(req: SetupOwnerRequest):
    if db.has_owner_account():
        raise HTTPException(status_code=403, detail="An Owner account is already configured. Please log in with your username/email and password.")
    if (req.setup_key or "").strip() != ADMIN_PASSCODE:
        raise HTTPException(status_code=403, detail="Invalid first-time Owner setup passcode.")
    try:
        owner = db.create_team_member(
            username=req.username,
            email=req.email,
            password=req.password,
            full_name=req.full_name,
            role="Owner",
        )
        logged_in = db.authenticate_user(owner["username"], req.password)
        return {"message": "Owner account created with full access!", "user": logged_in}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/admin/team")
def list_team_accounts(x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    require_owner(x_user_token=x_user_token, authorization=authorization)
    return {"members": db.list_team_members()}

@app.post("/api/admin/team")
def create_team_account(
    req: CreateTeamMemberRequest,
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    require_owner(x_user_token=x_user_token, authorization=authorization)
    try:
        member = db.create_team_member(
            username=req.username,
            email=req.email,
            password=req.password,
            full_name=req.full_name,
            role=req.role or "Editor",
        )
        return {"message": f"{member['role']} account '@{member['username']}' created successfully!", "member": member}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.put("/api/admin/team/{user_id}")
def update_team_account(
    user_id: int,
    req: UpdateTeamMemberRequest,
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    require_owner(x_user_token=x_user_token, authorization=authorization)
    try:
        updated = db.update_team_member(
            user_id=user_id,
            role=req.role,
            is_active=req.is_active,
            full_name=req.full_name,
        )
        return {"message": "Team member updated successfully!", "member": updated}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.delete("/api/admin/team/{user_id}")
def delete_team_account(
    user_id: int,
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    require_owner(x_user_token=x_user_token, authorization=authorization)
    try:
        db.delete_team_member(user_id=user_id)
        return {"message": "Team member account removed successfully!"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/admin/analytics")
def get_admin_analytics(
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    return db.get_admin_analytics()

@app.post("/api/upload-pdf")
async def upload_pdf(
    file: UploadFile = File(...),
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file selected.")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in [".pdf", ".txt", ".md"]:
        raise HTTPException(status_code=400, detail="Only PDF, TXT, or MD files are supported.")

    save_path = os.path.join(rag.documents_dir, file.filename)
    try:
        with open(save_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        chunks_added = rag.add_document(save_path)
        return {
            "message": f"Brochure '{file.filename}' ingested into vector knowledge base by Admin!",
            "chunks_created": chunks_added,
            "total_chunks_in_db": len(rag.chunks)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process document: {str(e)}")

@app.get("/api/documents")
def list_documents():
    return rag.get_stats()

@app.post("/api/documents/reindex")
def reindex_documents(
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    rag.index_documents()
    if not rag.chunks:
        rag.tfidf_matrix = None
    stats = rag.get_stats()
    return {
        "message": f"Re-indexed {stats['total_chunks']} chunks across {stats['total_documents']} documents!",
        "stats": stats,
    }

@app.delete("/api/documents/{file_name}")
def delete_document(
    file_name: str,
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    try:
        removed = rag.remove_document(file_name)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not removed:
        raise HTTPException(status_code=404, detail="Document not found.")
    return {
        "message": f"Document '{file_name}' removed and vector index rebuilt.",
        "stats": rag.get_stats(),
    }

@app.get("/api/faqs")
def get_faqs():
    return rag.faqs

@app.post("/api/faqs")
def add_faq(
    req: FAQRequest,
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    new_faq = rag.add_faq(
        question=req.question,
        answer=req.answer,
        category=req.category,
        target=req.target
    )
    return {"message": "FAQ added by Admin!", "faq": new_faq}

VIDEO_LANGUAGE_LABELS = {
    "en-IN": "English",
    "hi-IN": "Hindi",
    "ml-IN": "Malayalam",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
}

def _normalize_video_language(lang: Optional[str], strict: bool = False) -> str:
    raw = (lang or "").strip().lower()
    if not raw:
        return "en-IN"
    if raw in ("en", "en-in", "english"):
        return "en-IN"
    if raw in ("hi", "hi-in", "hindi"):
        return "hi-IN"
    if raw in ("ml", "ml-in", "malayalam"):
        return "ml-IN"
    if raw in ("ta", "ta-in", "tamil"):
        return "ta-IN"
    if raw in ("te", "te-in", "telugu"):
        return "te-IN"
    if strict:
        raise HTTPException(
            status_code=400,
            detail="Unsupported video language. Choose English (en-IN), Hindi (hi-IN), Malayalam (ml-IN), Tamil (ta-IN), or Telugu (te-IN).",
        )
    return "en-IN"

def _enrich_video_entry(video: Dict[str, Any]) -> Dict[str, Any]:
    lang_code = _normalize_video_language(video.get("language"), strict=False)
    video_url = str(video.get("video_url") or "").strip()
    file_exists = False
    if video_url.startswith("/static/videos/") and "placeholder" not in video_url.lower():
        rel_name = video_url.split("/static/videos/", 1)[1].split("?", 1)[0]
        safe_name = os.path.basename(rel_name)
        if safe_name and safe_name == rel_name:
            file_exists = os.path.isfile(os.path.join(FRONTEND_DIR, "videos", safe_name))
    elif video_url.startswith(("http://", "https://")):
        file_exists = True
    return {
        **video,
        "language": lang_code,
        "language_label": VIDEO_LANGUAGE_LABELS.get(lang_code, "English"),
        "file_exists": file_exists,
    }

@app.get("/api/videos")
def get_videos(language: Optional[str] = None):
    if language is not None and language.strip():
        target_lang = _normalize_video_language(language, strict=True)
        return [
            _enrich_video_entry(v)
            for v in rag.videos
            if _normalize_video_language(v.get("language"), strict=False) == target_lang
        ]
    return [_enrich_video_entry(v) for v in rag.videos]

@app.post("/api/upload-video")
async def upload_video(
    file: UploadFile = File(...),
    title: str = Form(...),
    exam: str = Form(...),
    stream: str = Form(...),
    language: str = Form("en-IN"),
    duration: str = Form(""),
    summary: str = Form(""),
    tags: str = Form(""),
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    if not file.filename:
        raise HTTPException(status_code=400, detail="No video selected.")

    normalized_language = _normalize_video_language(language, strict=True)
    language_label = VIDEO_LANGUAGE_LABELS[normalized_language]

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in VIDEO_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Only MP4, WebM, OGG, or MOV videos are supported.")

    videos_dir = os.path.join(FRONTEND_DIR, "videos")
    os.makedirs(videos_dir, exist_ok=True)
    original_stem = os.path.splitext(os.path.basename(file.filename))[0]
    safe_stem = re.sub(r"[^A-Za-z0-9_-]+", "_", original_stem).strip("_") or "explainer_video"
    lang_slug = normalized_language.lower()
    safe_filename = f"{safe_stem}_{lang_slug}_{uuid.uuid4().hex[:8]}{ext}"
    save_path = os.path.join(videos_dir, safe_filename)
    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    new_video = {
        "id": f"vid_{len(rag.videos) + 1}",
        "title": title.strip(),
        "exam": exam.strip(),
        "stream": stream.strip(),
        "language": normalized_language,
        "language_label": language_label,
        "video_url": f"/static/videos/{safe_filename}",
        "duration": duration.strip(),
        "summary": summary.strip(),
        "tags": [tag.strip() for tag in tags.split(",") if tag.strip()]
    }
    rag.videos.append(new_video)
    with open(rag.videos_file, "w", encoding="utf-8") as f:
        json.dump(rag.videos, f, ensure_ascii=False, indent=2)
    return {
        "message": f"Video '{safe_filename}' uploaded for {exam.strip()} ({language_label})!",
        "video": _enrich_video_entry(new_video),
    }

@app.post("/api/videos")
def add_video(
    req: VideoRequest,
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    normalized_language = _normalize_video_language(req.language, strict=True)
    language_label = VIDEO_LANGUAGE_LABELS[normalized_language]
    new_video = {
        "id": f"vid_{len(rag.videos) + 1}",
        "title": req.title.strip(),
        "exam": req.exam.strip(),
        "stream": req.stream.strip(),
        "language": normalized_language,
        "language_label": language_label,
        "video_url": req.video_url or "/static/videos/placeholder.mp4",
        "duration": req.duration,
        "summary": req.summary,
        "tags": req.tags or []
    }
    rag.videos.append(new_video)
    with open(rag.videos_file, "w", encoding="utf-8") as f:
        json.dump(rag.videos, f, ensure_ascii=False, indent=2)
    return {
        "message": f"Video added for {req.exam.strip()} ({language_label})!",
        "video": _enrich_video_entry(new_video),
    }

# -------------------------------------------------------------
# Rank Predictor (Score -> Estimated Rank / Percentile / GATE Score)
# -------------------------------------------------------------
@app.get("/api/rank-predictor/meta")
def rank_predictor_meta():
    return get_rank_predictor_metadata()

@app.post("/api/rank-predictor")
def rank_predictor_endpoint(req: RankPredictorRequest):
    try:
        return predict_rank(
            exam=req.exam,
            score=req.score,
            difficulty=req.difficulty or "moderate",
            board_pcm_pct=req.board_pcm_pct,
            category=req.category or "General",
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

# -------------------------------------------------------------
# Rank-Based College Predictor & Preference List Endpoints
# -------------------------------------------------------------
@app.get("/api/college-predictor/meta")
def college_predictor_meta():
    return get_predictor_metadata()

@app.get("/api/predictors/data-status")
def predictors_data_status():
    cp_meta = get_predictor_metadata()
    rp_stats = load_allotment_rank_stats()
    return {
        "allotment_pdfs_active": bool(cp_meta.get("allotment_pdfs_active") or rp_stats.get("streams")),
        "college_predictor_entries": cp_meta.get("allotment_entries_count", 0),
        "total_predictor_entries": cp_meta.get("total_entries", 0),
        "source_files": cp_meta.get("allotment_source_files", []),
        "generated_at": cp_meta.get("allotment_generated_at", ""),
        "streams": {
            k: {
                "exam": v.get("exam"),
                "phase": v.get("phase"),
                "total_allotted_rows": v.get("total_allotted_rows"),
                "unique_colleges": v.get("unique_colleges"),
                "unique_branches": v.get("unique_branches"),
                "min_rank": v.get("min_rank"),
                "max_rank": v.get("max_rank"),
            }
            for k, v in (rp_stats.get("streams") or {}).items()
        },
    }

@app.post("/api/predictors/sync-allotment-pdfs")
def sync_predictors_from_allotment_pdfs(
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    try:
        summary = rebuild_allotment_data(docs_dir=rag.documents_dir, verbose=False)
        return {
            "message": f"Updated predictors from {len(summary['source_files'])} official allotment PDFs ({summary['total_college_branch_entries']:,} college-branch cutoffs).",
            "summary": summary,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to parse allotment PDFs: {str(e)}")

@app.post("/api/college-predictor")
def college_predictor_endpoint(req: CollegePredictorRequest):
    try:
        return predict_colleges(
            exam=req.exam,
            rank=req.rank,
            category=req.category or "General",
            branch=req.branch or "All",
            college_type=req.college_type or "All",
            domicile=req.domicile or "All",
            gender=req.gender or "Gender-Neutral",
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/college-predictor/preferences")
def get_college_preferences(x_user_token: Optional[str] = Header(None), authorization: Optional[str] = Header(None)):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    profile = current_user.get("profile") or {}
    return {
        "preferences": profile.get("college_preferences", []),
        "last_query": profile.get("last_predictor_query", None),
    }

@app.post("/api/college-predictor/preferences")
def save_college_preferences(
    req: SavePreferencesRequest,
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    current_user = get_current_user(x_user_token=x_user_token, authorization=authorization)
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required to save preferences.")

    cleaned_prefs = []
    seen_ids = set()
    for item in req.preferences[:100]:
        cid = str(item.get("id", "")).strip()
        if not cid or cid in seen_ids:
            continue
        seen_ids.add(cid)
        cleaned_prefs.append({
            "id": cid,
            "exam": str(item.get("exam", "")),
            "college": str(item.get("college", "")),
            "location": str(item.get("location", "")),
            "type": str(item.get("type", "")),
            "branch": str(item.get("branch", "")),
            "quota": str(item.get("quota", "")),
            "fee_estimate": str(item.get("fee_estimate", "")),
            "category": str(item.get("category", "General")),
            "closing_rank": item.get("closing_rank"),
            "chance_tier": str(item.get("chance_tier", "")),
            "chance_label": str(item.get("chance_label", "")),
        })

    update_payload: Dict[str, Any] = {"college_preferences": cleaned_prefs}
    if req.last_query is not None:
        update_payload["last_predictor_query"] = req.last_query

    updated_profile = db.update_user_profile(current_user["id"], update_payload)
    return {
        "message": "College preference list saved to your profile!",
        "preferences": updated_profile.get("college_preferences", []),
        "profile": updated_profile,
    }

# -------------------------------------------------------------
# Top College Rankings & Internet Reviews Explorer Endpoint
# -------------------------------------------------------------
RANKINGS_FILE = os.path.join(DATA_DIR, "college_rankings.json")

def load_college_rankings() -> Dict[str, Any]:
    if not os.path.exists(RANKINGS_FILE):
        return {"metadata": {}, "categories": []}
    with open(RANKINGS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

@app.get("/api/college-rankings")
def get_college_rankings(category: Optional[str] = None, search: Optional[str] = None):
    data = load_college_rankings()
    categories = data.get("categories", [])
    metadata = data.get("metadata", {})

    summary_categories = [
        {
            "id": c["id"],
            "label": c["label"],
            "short_label": c.get("short_label", c["label"]),
            "icon": c.get("icon", "fa-ranking-star"),
            "primary_exam": c.get("primary_exam", ""),
            "count": len(c.get("colleges", [])),
        }
        for c in categories
    ]

    selected_id = (category or "").strip().lower()
    if not selected_id and categories:
        selected_id = categories[0]["id"]

    active_category = next((c for c in categories if c["id"].lower() == selected_id), None)
    if not active_category:
        raise HTTPException(status_code=404, detail="Ranking category not found.")

    colleges = list(active_category.get("colleges", []))
    if search and search.strip():
        q = search.strip().lower()
        colleges = [
            col for col in colleges
            if q in col.get("name", "").lower()
            or q in col.get("location", "").lower()
            or q in col.get("exam", "").lower()
            or q in col.get("highlights", "").lower()
        ]

    from urllib.parse import quote_plus
    enriched = []
    for col in colleges:
        query = quote_plus(f"{col['name']} student reviews placements")
        row = dict(col)
        row["review_search_url"] = f"https://www.google.com/search?q={query}"
        enriched.append(row)

    return {
        "metadata": metadata,
        "categories": summary_categories,
        "active_category": {
            "id": active_category["id"],
            "label": active_category["label"],
            "short_label": active_category.get("short_label", active_category["label"]),
            "icon": active_category.get("icon", "fa-ranking-star"),
            "primary_exam": active_category.get("primary_exam", ""),
        },
        "colleges": enriched,
        "total": len(enriched),
    }

# -------------------------------------------------------------
# Unified College Compare & Internet Reviews Catalog Endpoints
# -------------------------------------------------------------
def build_unified_college_catalog() -> List[Dict[str, Any]]:
    """Merges college cutoff records and NIRF 2025 rankings into one searchable catalog."""
    from urllib.parse import quote_plus

    by_key: Dict[str, Dict[str, Any]] = {}

    def norm_key(name: str) -> str:
        return re.sub(r"[^a-z0-9]+", " ", (name or "").lower()).strip()

    # 1. Load cutoff entries (KEAM, JEE Main, NEET-UG, GATE, NEET PG, MHT CET, TS/AP EAMCET, CLAT)
    cutoff_data = load_college_cutoffs()
    for row in cutoff_data.get("colleges", []):
        cname = row.get("college", "").strip()
        if not cname:
            continue
        key = norm_key(cname)
        if key not in by_key:
            slug = re.sub(r"[^a-z0-9]+", "_", cname.lower()).strip("_")[:48]
            by_key[key] = {
                "id": f"col_{slug}",
                "name": cname,
                "location": row.get("location", "India"),
                "type": row.get("type", ""),
                "exams": [],
                "branches": [],
                "fee_estimate": row.get("fee_estimate", ""),
                "quota": row.get("quota", ""),
                "closing_ranks": row.get("closing_ranks", {}),
                "nirf_rank": None,
                "nirf_category": None,
                "nirf_score": None,
                "highlights": "",
            }
        item = by_key[key]
        if row.get("exam") and row["exam"] not in item["exams"]:
            item["exams"].append(row["exam"])
        if row.get("branch") and row["branch"] not in item["branches"]:
            item["branches"].append(row["branch"])
        # Keep the broadest/lowest fee summary only if blank
        if not item["fee_estimate"] and row.get("fee_estimate"):
            item["fee_estimate"] = row["fee_estimate"]

    # 2. Merge NIRF 2025 rankings
    rank_data = load_college_rankings()
    for cat in rank_data.get("categories", []):
        cat_label = cat.get("short_label") or cat.get("label", "")
        for col in cat.get("colleges", []):
            cname = col.get("name", "").strip()
            if not cname:
                continue
            key = norm_key(cname)
            if key not in by_key:
                slug = re.sub(r"[^a-z0-9]+", "_", cname.lower()).strip("_")[:48]
                by_key[key] = {
                    "id": f"col_{slug}",
                    "name": cname,
                    "location": col.get("location", "India"),
                    "type": col.get("type", ""),
                    "exams": [],
                    "branches": [cat_label] if cat_label else [],
                    "fee_estimate": "Check official portal",
                    "quota": "All India / Institute Quota",
                    "closing_ranks": {},
                    "nirf_rank": col.get("rank"),
                    "nirf_category": cat_label,
                    "nirf_score": col.get("nirf_score"),
                    "highlights": col.get("highlights", ""),
                }
            else:
                item = by_key[key]
                if item["nirf_rank"] is None or (col.get("rank") and col["rank"] < item["nirf_rank"]):
                    item["nirf_rank"] = col.get("rank")
                    item["nirf_category"] = cat_label
                if col.get("nirf_score") is not None:
                    item["nirf_score"] = col.get("nirf_score")
                if not item["highlights"] and col.get("highlights"):
                    item["highlights"] = col["highlights"]

            exam_str = col.get("exam", "")
            if exam_str and exam_str not in by_key[key]["exams"]:
                by_key[key]["exams"].append(exam_str)

    # 3. Attach live external review search links
    catalog = []
    for item in by_key.values():
        q_reviews = quote_plus(f"{item['name']} student reviews pros cons")
        q_placements = quote_plus(f"{item['name']} placements package fees")
        q_reddit = quote_plus(f"site:reddit.com {item['name']} review")
        item["review_links"] = {
            "web_reviews": f"https://www.google.com/search?q={q_reviews}",
            "placements": f"https://www.google.com/search?q={q_placements}",
            "student_forum": f"https://www.google.com/search?q={q_reddit}",
        }
        catalog.append(item)

    catalog.sort(key=lambda c: (c["nirf_rank"] is None, c["nirf_rank"] or 999, c["name"].lower()))
    return catalog

@app.get("/api/colleges/catalog")
def get_colleges_catalog(search: Optional[str] = None, exam: Optional[str] = None):
    catalog = build_unified_college_catalog()
    if exam and exam.strip() and exam.strip().lower() != "all":
        ex_q = exam.strip().lower()
        catalog = [c for c in catalog if any(ex_q in e.lower() for e in c["exams"])]
    if search and search.strip():
        q = search.strip().lower()
        catalog = [
            c for c in catalog
            if q in c["name"].lower()
            or q in c["location"].lower()
            or q in c["type"].lower()
            or any(q in e.lower() for e in c["exams"])
            or any(q in b.lower() for b in c["branches"])
        ]
    return {"total": len(catalog), "colleges": catalog}

@app.post("/api/colleges/compare")
def compare_colleges_endpoint(req: CompareCollegesRequest):
    ids = [cid.strip() for cid in (req.college_ids or []) if cid and cid.strip()]
    # Preserve order while deduplicating
    unique_ids = list(dict.fromkeys(ids))
    if len(unique_ids) < 2:
        raise HTTPException(status_code=400, detail="Please select at least 2 colleges to compare.")
    if len(unique_ids) > 3:
        unique_ids = unique_ids[:3]

    catalog_map = {c["id"]: c for c in build_unified_college_catalog()}
    selected = [catalog_map[cid] for cid in unique_ids if cid in catalog_map]
    if len(selected) < 2:
        raise HTTPException(status_code=404, detail="Selected colleges were not found in the catalog.")
    return {
        "colleges": selected,
        "disclaimer": "Fees and closing ranks are indicative reference trends. Use the linked review portals and official counselling sites to verify current details.",
    }

# -------------------------------------------------------------
# List of Courses Explorer Endpoint
# -------------------------------------------------------------
COURSES_FILE = os.path.join(DATA_DIR, "courses_catalog.json")

def load_courses_catalog() -> Dict[str, Any]:
    if not os.path.exists(COURSES_FILE):
        return {"metadata": {}, "courses": []}
    with open(COURSES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

@app.get("/api/courses")
def get_courses_list(
    interest: Optional[str] = None,
    search: Optional[str] = None,
    sort: Optional[str] = "popularity",
):
    data = load_courses_catalog()
    all_courses = list(data.get("courses", []))

    # Compute counts per Education Interest across the full catalog
    interest_counts: Dict[str, int] = {}
    for c in all_courses:
        key = c.get("interest", "Other")
        interest_counts[key] = interest_counts.get(key, 0) + 1
    interests = [
        {"name": k, "count": v}
        for k, v in sorted(interest_counts.items(), key=lambda x: (-x[1], x[0].lower()))
    ]

    filtered = all_courses
    if interest and interest.strip() and interest.strip().lower() != "all":
        iq = interest.strip().lower()
        filtered = [c for c in filtered if c.get("interest", "").lower() == iq]

    if search and search.strip():
        sq = search.strip().lower()
        filtered = [
            c for c in filtered
            if sq in c.get("name", "").lower()
            or sq in c.get("interest", "").lower()
            or sq in c.get("degrees_offered", "").lower()
            or sq in c.get("entrance_exams", "").lower()
            or sq in c.get("description", "").lower()
        ]

    sort_mode = (sort or "popularity").strip().lower()
    if sort_mode == "alphabetical":
        filtered.sort(key=lambda c: c.get("name", "").lower())
    else:
        filtered.sort(key=lambda c: (c.get("popularity_rank", 99), c.get("name", "").lower()))

    return {
        "metadata": data.get("metadata", {}),
        "total": len(filtered),
        "all_count": len(all_courses),
        "interests": interests,
        "courses": filtered,
    }

# -------------------------------------------------------------
# Live Exam News, Notifications & Calendar Endpoints
# -------------------------------------------------------------
@app.get("/api/news")
def get_exam_news(exam: Optional[str] = None, category: Optional[str] = None):
    sync_meta = get_sync_metadata()
    import time
    last_sync_ts = sync_meta.get("last_synced_timestamp", 0)
    if time.time() - last_sync_ts > 1800:
        start_background_live_sync()

    all_news = load_news_data()
    if exam and exam.lower() != "all":
        all_news = [n for n in all_news if n.get("exam", "").lower() == exam.lower() or n.get("exam", "").lower() == "all"]
    if category and category.lower() != "all":
        all_news = [n for n in all_news if n.get("category", "").lower() == category.lower()]
    return {
        "total": len(all_news),
        "news": all_news,
        "sync_meta": get_sync_metadata()
    }

@app.post("/api/news/sync")
def sync_live_exam_news():
    return fetch_live_exam_updates()

@app.post("/api/news")
def create_exam_news(
    req: NewsRequest,
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    news_items = load_news_data()
    
    new_item = {
        "id": f"news_{uuid.uuid4().hex[:8]}",
        "title": req.title.strip(),
        "exam": req.exam.strip(),
        "category": req.category.strip() if req.category else "General",
        "date": req.date.strip() if req.date else "Nov 2026",
        "deadline_date": req.deadline_date.strip() if req.deadline_date else "",
        "summary": req.summary.strip(),
        "urgent": bool(req.urgent),
        "link": req.link.strip() if req.link else "",
        "parent_tip": req.parent_tip.strip() if req.parent_tip else "",
        "source": "admin_manual",
        "auto_synced": False
    }
    new_item = localize_news_item(new_item)
    
    # Prepend new alert to the top
    news_items.insert(0, new_item)
    save_news_data(news_items)
    return {"message": "Live exam alert published successfully!", "news": new_item}

@app.delete("/api/news/{news_id}")
def delete_exam_news(
    news_id: str,
    x_admin_key: Optional[str] = Header(None),
    x_user_token: Optional[str] = Header(None),
    authorization: Optional[str] = Header(None),
):
    verify_admin(x_admin_key=x_admin_key, x_user_token=x_user_token, authorization=authorization)
    news_items = load_news_data()
    filtered = [n for n in news_items if n.get("id") != news_id]
    if len(filtered) == len(news_items):
        raise HTTPException(status_code=404, detail="News item not found.")
    save_news_data(filtered)
    return {"message": "News item removed successfully!"}

if os.path.exists(FRONTEND_DIR):
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")

    @app.get("/")
    def read_root():
        index_file = os.path.join(FRONTEND_DIR, "index.html")
        if os.path.exists(index_file):
            return FileResponse(index_file, headers={"Cache-Control": "no-store, no-cache, must-revalidate"})
        return {"message": "Entrance Sahaayi API running."}
