"""
Gemini RAG Answer Synthesizer for Entrance Sahaayi.

Uses the current Google GenAI SDK (`google-genai`) and the Interactions API
(`client.interactions.create`) to synthesize natural, concise, strictly grounded
answers directly from the chunks retrieved out of admin-uploaded PDFs/brochures.

- Reads `GEMINI_API_KEY` (and optional `GEMINI_MODEL`, default `gemini-helium`)
  from environment variables or the project root `.env` file.
- Never prints or logs the API key.
- Sets `store=False` for student privacy.
- Falls back silently (returns `None`) if the SDK is missing, no key is set,
  or a transient network/quota error occurs.
"""

import os
from typing import Any, Dict, List, Optional

from email_service import _load_dotenv_if_present

DEFAULT_GEMINI_MODEL = "gemini-helium"

LANGUAGE_LABELS = {
    "en-IN": "English",
    "hi-IN": "Hindi",
    "ml-IN": "Malayalam",
    "ta-IN": "Tamil",
    "te-IN": "Telugu",
}

try:
    from google import genai
    HAS_GOOGLE_GENAI = True
except ImportError:
    genai = None
    HAS_GOOGLE_GENAI = False


def get_gemini_config() -> Dict[str, Any]:
    _load_dotenv_if_present()
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    model = os.environ.get("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip() or DEFAULT_GEMINI_MODEL
    return {
        "api_key": api_key,
        "model": model,
        "sdk_installed": HAS_GOOGLE_GENAI,
    }


def is_gemini_configured() -> bool:
    cfg = get_gemini_config()
    return bool(cfg["sdk_installed"] and cfg["api_key"])


def synthesize_grounded_answer(
    query: str,
    retrieved_sources: List[Dict[str, Any]],
    persona: str = "Student",
    exam_context: Optional[str] = None,
    language: str = "en-IN",
    history: Optional[List[Dict[str, Any]]] = None,
    user_profile: Optional[Dict[str, Any]] = None,
) -> Optional[str]:
    """
    Calls Gemini to produce a pinpoint, natural-language answer strictly grounded
    in `retrieved_sources` (plus optional saved student marksheet profile).
    Returns `None` when Gemini is unavailable or fails, allowing graceful fallback.
    """
    cfg = get_gemini_config()
    if not (cfg["sdk_installed"] and cfg["api_key"]):
        return None
    if not retrieved_sources:
        return None

    lang_name = LANGUAGE_LABELS.get(language, "English")
    persona_label = "Parent" if (persona or "").lower() == "parent" else "Student"

    system_instruction = (
        "You are Sree, the career guidance and entrance exam assistant for Entrance Sahaayi.\n"
        "Strict rules:\n"
        "1. Answer ONLY what the user actually asked — be concise, direct, and natural like Gemini.\n"
        "   Example: If asked 'JEE full form', reply simply 'Joint Entrance Examination' with no extra filler.\n"
        "2. Base every factual claim (fees, dates, cutoffs, eligibility, syllabus, rules) STRICTLY on the "
        "OFFICIAL DOCUMENT EXCERPTS provided below and (if relevant) the user's saved profile.\n"
        "3. NEVER dump raw brochure paragraphs, Table of Contents, or unrelated FAQ questions.\n"
        "4. NEVER tell the user to 'refer to Chapter X' or 'read Para Y of the Information Bulletin' — "
        "extract and explain the actual answer clearly in plain language.\n"
        "5. If the provided excerpts truly do not contain the answer, say clearly in one polite sentence "
        "that the uploaded documents do not specify this detail. Never guess or fabricate numbers.\n"
        f"6. Respond strictly in {lang_name} using natural, easy-to-read phrasing.\n"
        f"7. Audience persona: {persona_label} "
        + ("(warm, simple, clear for families)." if persona_label == "Parent" else "(direct, accurate, exam-focused).")
    )

    excerpts_block_parts: List[str] = []
    for i, src in enumerate(retrieved_sources[:6], 1):
        label = src.get("source") or src.get("file_name") or f"Document {i}"
        content = (src.get("content") or "").strip()
        if content:
            excerpts_block_parts.append(f"[Excerpt {i} — {label}]\n{content[:1800]}")
    excerpts_block = "\n\n".join(excerpts_block_parts)

    profile_block = ""
    if user_profile and (user_profile.get("stream") or user_profile.get("class12_marks") is not None):
        bits = []
        if user_profile.get("stream"):
            bits.append(f"Stream: {user_profile['stream']}")
        if user_profile.get("class12_marks") is not None:
            bits.append(f"Class 12 Overall: {user_profile['class12_marks']}%")
        for subj, key in (("Physics", "physics"), ("Chemistry", "chemistry"), ("Mathematics", "math"), ("Biology", "bio")):
            val = user_profile.get(key)
            if val is not None and val != 0:
                bits.append(f"{subj}: {val}%")
        if bits:
            profile_block = "\n\nSAVED USER ACADEMIC PROFILE:\n" + ", ".join(bits)

    history_block = ""
    if history:
        recent = history[-4:]
        lines = []
        for h in recent:
            role = "User" if h.get("sender") == "user" else "Sree"
            lines.append(f"{role}: {(h.get('content') or '')[:300]}")
        if lines:
            history_block = "\n\nRECENT CONVERSATION:\n" + "\n".join(lines)

    exam_line = f"Active Exam Topic: {exam_context}\n" if exam_context else ""
    prompt = (
        f"{exam_line}"
        f"OFFICIAL DOCUMENT EXCERPTS:\n{excerpts_block}"
        f"{profile_block}"
        f"{history_block}\n\n"
        f"USER QUESTION:\n{query.strip()}\n\n"
        "Answer cleanly and concisely using only the facts above."
    )

    try:
        client = genai.Client(api_key=cfg["api_key"])
        interaction = client.interactions.create(
            model=cfg["model"],
            system_instruction=system_instruction,
            input=prompt,
            store=False,
        )
        text = (interaction.output_text or "").strip()
        return text if text else None
    except Exception as exc:
        print(f"[GeminiSynthesizer] Falling back to offline extractor ({type(exc).__name__}).")
        return None
