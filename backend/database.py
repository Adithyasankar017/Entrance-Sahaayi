import sqlite3
import os
import re
import hashlib
import hmac
import secrets
import time
import json
import uuid
from typing import Optional, List, Dict, Any

class DatabaseManager:
    """
    SQLite Database Manager for Entrance Sahaayi.
    Handles user accounts, authentication tokens, profile data,
    chat sessions (topics), and conversation message history.
    """
    def __init__(self, db_path: str = None):
        if db_path is None:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            db_path = os.path.join(base_dir, "database.db")
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    def close(self):
        """No-op for connection per call design or cleanup."""
        pass

    def init_db(self):
        """Creates required SQLite tables if they do not exist."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Users table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email TEXT UNIQUE NOT NULL,
                    username TEXT,
                    password_hash TEXT NOT NULL,
                    salt TEXT NOT NULL,
                    full_name TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'Student',
                    is_active INTEGER NOT NULL DEFAULT 1,
                    profile_json TEXT,
                    token TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # Safe lightweight migrations for existing databases
            existing_cols = {
                row["name"]
                for row in cursor.execute("PRAGMA table_info(users)").fetchall()
            }
            if "username" not in existing_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN username TEXT;")
            if "is_active" not in existing_cols:
                cursor.execute("ALTER TABLE users ADD COLUMN is_active INTEGER NOT NULL DEFAULT 1;")
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username_unique
                ON users(username)
                WHERE username IS NOT NULL AND username != '';
            """)

            # Chat sessions (topics) table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    id TEXT PRIMARY KEY,
                    user_id INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    persona TEXT DEFAULT 'Student',
                    exam_context TEXT,
                    language TEXT DEFAULT 'en-IN',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)

            # Chat messages table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    sender TEXT NOT NULL,
                    content TEXT NOT NULL,
                    sources_json TEXT,
                    confidence REAL DEFAULT 0.0,
                    is_faq INTEGER DEFAULT 0,
                    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
                );
            """)

            # Password reset verification codes table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS password_reset_tokens (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    email TEXT NOT NULL,
                    code_hash TEXT NOT NULL,
                    expires_at INTEGER NOT NULL,
                    used INTEGER DEFAULT 0,
                    attempts INTEGER DEFAULT 0,
                    created_at INTEGER NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)
            conn.commit()

    # -------------------------------------------------------------
    # Password Hashing Utilities
    # -------------------------------------------------------------
    def _hash_password(self, password: str, salt: Optional[str] = None) -> tuple[str, str]:
        if not salt:
            salt = secrets.token_hex(16)
        pwd_bytes = password.encode('utf-8')
        salt_bytes = salt.encode('utf-8')
        hashed = hashlib.pbkdf2_hmac('sha256', pwd_bytes, salt_bytes, 100000).hex()
        return hashed, salt

    # -------------------------------------------------------------
    # User Authentication & Profile Methods
    # -------------------------------------------------------------
    def _normalize_username(self, username: Optional[str]) -> Optional[str]:
        if not username:
            return None
        clean = username.strip().lower()
        if not clean:
            return None
        if not re.match(r"^[a-z0-9._-]{3,30}$", clean):
            raise ValueError("Username must be 3–30 characters using letters, numbers, dots, underscores, or hyphens.")
        return clean

    def _serialize_user_row(self, row: sqlite3.Row, include_token: bool = True) -> Dict[str, Any]:
        profile = json.loads(row["profile_json"]) if row["profile_json"] else {}
        data = {
            "id": row["id"],
            "email": row["email"],
            "username": row["username"] if "username" in row.keys() else None,
            "full_name": row["full_name"],
            "role": row["role"],
            "is_active": bool(row["is_active"]) if "is_active" in row.keys() else True,
            "profile": profile,
            "created_at": row["created_at"] if "created_at" in row.keys() else None,
        }
        if include_token:
            data["token"] = row["token"]
        return data

    def register_user(self, email: str, password: str, full_name: str, role: str = "Student", profile_data: Optional[Dict] = None, username: Optional[str] = None) -> Dict[str, Any]:
        email = email.strip().lower()
        if not email or not password or not full_name:
            raise ValueError("Email, password, and full name are required.")
        if len(password) < 6:
            raise ValueError("Password must be at least 6 characters long.")
        clean_username = self._normalize_username(username)

        hashed, salt = self._hash_password(password)
        token = secrets.token_hex(32)
        profile_json = json.dumps(profile_data or {})

        with self.get_connection() as conn:
            cursor = conn.cursor()
            try:
                cursor.execute("""
                    INSERT INTO users (email, username, password_hash, salt, full_name, role, is_active, profile_json, token)
                    VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)
                """, (email, clean_username, hashed, salt, full_name.strip(), role, profile_json, token))
                user_id = cursor.lastrowid
                conn.commit()
            except sqlite3.IntegrityError as exc:
                msg = str(exc).lower()
                if "username" in msg:
                    raise ValueError("An account with this username already exists.")
                raise ValueError("An account with this email already exists.")

        return {
            "id": user_id,
            "email": email,
            "username": clean_username,
            "full_name": full_name.strip(),
            "role": role,
            "is_active": True,
            "profile": profile_data or {},
            "token": token
        }

    def authenticate_user(self, email: str, password: str) -> Dict[str, Any]:
        identifier = (email or "").strip().lower()
        if not identifier or not password:
            raise ValueError("Invalid username/email or password.")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM users WHERE LOWER(email) = ? OR (username IS NOT NULL AND LOWER(username) = ?)",
                (identifier, identifier)
            )
            row = cursor.fetchone()
            if not row:
                raise ValueError("Invalid username/email or password.")

            if "is_active" in row.keys() and not bool(row["is_active"]):
                raise ValueError("This account has been deactivated. Contact the project Owner.")

            stored_hash = row["password_hash"]
            salt = row["salt"]
            input_hash, _ = self._hash_password(password, salt)

            if not hmac.compare_digest(input_hash, stored_hash):
                raise ValueError("Invalid username/email or password.")

            # Generate fresh token
            new_token = secrets.token_hex(32)
            cursor.execute("UPDATE users SET token = ? WHERE id = ?", (new_token, row["id"]))
            conn.commit()

            user_data = self._serialize_user_row(row, include_token=False)
            user_data["token"] = new_token
            return user_data

    def get_user_by_token(self, token: str) -> Optional[Dict[str, Any]]:
        if not token:
            return None
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE token = ?", (token,))
            row = cursor.fetchone()
            if not row:
                return None
            if "is_active" in row.keys() and not bool(row["is_active"]):
                return None
            return self._serialize_user_row(row, include_token=True)

    # -------------------------------------------------------------
    # Team Role-Based Access Management (Owner & Limited Editors)
    # -------------------------------------------------------------
    def count_active_owners(self) -> int:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'Owner' AND is_active = 1")
            return int(cursor.fetchone()[0])

    def has_owner_account(self) -> bool:
        return self.count_active_owners() > 0

    def list_team_members(self) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT * FROM users
                WHERE role IN ('Owner', 'Editor')
                ORDER BY CASE WHEN role = 'Owner' THEN 0 ELSE 1 END, id ASC
            """)
            return [self._serialize_user_row(row, include_token=False) for row in cursor.fetchall()]

    def create_team_member(self, username: str, email: str, password: str, full_name: str, role: str = "Editor") -> Dict[str, Any]:
        if role not in ("Owner", "Editor"):
            raise ValueError("Team role must be either 'Owner' or 'Editor'.")
        clean_username = self._normalize_username(username)
        if not clean_username:
            raise ValueError("Username is required for team accounts.")
        created = self.register_user(
            email=email,
            password=password,
            full_name=full_name,
            role=role,
            profile_data={},
            username=clean_username
        )
        created.pop("token", None)
        return created

    def update_team_member(self, user_id: int, role: Optional[str] = None, is_active: Optional[bool] = None, full_name: Optional[str] = None) -> Dict[str, Any]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ? AND role IN ('Owner', 'Editor')", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Team member not found.")

            new_role = row["role"]
            if role is not None:
                if role not in ("Owner", "Editor"):
                    raise ValueError("Role must be 'Owner' or 'Editor'.")
                new_role = role

            new_active = bool(row["is_active"])
            if is_active is not None:
                new_active = bool(is_active)

            # Prevent locking out the project by demoting/deactivating the last active Owner
            if row["role"] == "Owner" and bool(row["is_active"]) and (new_role != "Owner" or not new_active):
                cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'Owner' AND is_active = 1")
                if int(cursor.fetchone()[0]) <= 1:
                    raise ValueError("Cannot remove or deactivate the last active Owner account.")

            new_name = full_name.strip() if (full_name and full_name.strip()) else row["full_name"]
            if not new_active:
                cursor.execute(
                    "UPDATE users SET role = ?, is_active = 0, full_name = ?, token = NULL WHERE id = ?",
                    (new_role, new_name, user_id)
                )
            else:
                cursor.execute(
                    "UPDATE users SET role = ?, is_active = 1, full_name = ? WHERE id = ?",
                    (new_role, new_name, user_id)
                )
            conn.commit()
            updated = cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return self._serialize_user_row(updated, include_token=False)

    def delete_team_member(self, user_id: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ? AND role IN ('Owner', 'Editor')", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("Team member not found.")
            if row["role"] == "Owner" and bool(row["is_active"]):
                cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'Owner' AND is_active = 1")
                if int(cursor.fetchone()[0]) <= 1:
                    raise ValueError("Cannot delete the last active Owner account.")
            cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
            return cursor.rowcount > 0

    def update_user_profile(self, user_id: int, profile_data: Dict[str, Any]) -> Dict[str, Any]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT profile_json FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("User not found.")

            existing_profile = json.loads(row["profile_json"]) if row["profile_json"] else {}
            existing_profile.update(profile_data)
            updated_json = json.dumps(existing_profile)

            cursor.execute("UPDATE users SET profile_json = ? WHERE id = ?", (updated_json, user_id))
            conn.commit()
            return existing_profile

    def clear_user_marksheet(self, user_id: int) -> Dict[str, Any]:
        """Removes saved marksheet and extracted mark fields from a user's profile JSON."""
        keys_to_remove = {
            "stream",
            "class12_marks",
            "physics",
            "chemistry",
            "math",
            "bio",
            "marksheet_saved",
            "marksheet_filename",
            "marksheet_uploaded_at",
            "marksheet_snippet",
            "marksheet_text",
            "recommendations",
            "source_type",
        }
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT profile_json FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("User not found.")

            existing_profile = json.loads(row["profile_json"]) if row["profile_json"] else {}
            cleaned_profile = {k: v for k, v in existing_profile.items() if k not in keys_to_remove}
            cursor.execute("UPDATE users SET profile_json = ? WHERE id = ?", (json.dumps(cleaned_profile), user_id))
            conn.commit()
            return cleaned_profile

    def update_user_account(
        self,
        user_id: int,
        full_name: Optional[str] = None,
        username: Optional[str] = None,
        email: Optional[str] = None,
        stream: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Updates a user's core account details (full name, username, email, and optional stream)."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("User not found.")

            new_name = row["full_name"]
            if full_name is not None:
                trimmed = full_name.strip()
                if not trimmed:
                    raise ValueError("Full name cannot be empty.")
                new_name = trimmed

            new_email = row["email"]
            if email is not None:
                clean_email = email.strip().lower()
                if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean_email):
                    raise ValueError("Please enter a valid email address.")
                dup_email = cursor.execute(
                    "SELECT id FROM users WHERE LOWER(email) = ? AND id != ?",
                    (clean_email, user_id),
                ).fetchone()
                if dup_email:
                    raise ValueError("An account with this email address already exists.")
                new_email = clean_email

            new_username = row["username"] if "username" in row.keys() else None
            if username is not None:
                if username.strip() == "":
                    if row["role"] in ("Owner", "Editor"):
                        raise ValueError("Username is required for team accounts.")
                    new_username = None
                else:
                    clean_username = self._normalize_username(username)
                    dup_user = cursor.execute(
                        "SELECT id FROM users WHERE username IS NOT NULL AND LOWER(username) = ? AND id != ?",
                        (clean_username, user_id),
                    ).fetchone()
                    if dup_user:
                        raise ValueError("This username is already taken. Please choose another.")
                    new_username = clean_username

            existing_profile = json.loads(row["profile_json"]) if row["profile_json"] else {}
            if stream is not None:
                clean_stream = stream.strip()
                if clean_stream:
                    existing_profile["stream"] = clean_stream
                else:
                    existing_profile.pop("stream", None)

            try:
                cursor.execute(
                    """
                    UPDATE users
                    SET full_name = ?, username = ?, email = ?, profile_json = ?
                    WHERE id = ?
                    """,
                    (new_name, new_username, new_email, json.dumps(existing_profile), user_id),
                )
                conn.commit()
            except sqlite3.IntegrityError as exc:
                msg = str(exc).lower()
                if "username" in msg:
                    raise ValueError("This username is already taken. Please choose another.")
                raise ValueError("An account with this email address already exists.")

            updated = cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return self._serialize_user_row(updated, include_token=True)

    def change_user_password(self, user_id: int, current_password: str, new_password: str) -> Dict[str, Any]:
        """Verifies current password, updates hash with a fresh salt, and rotates session token."""
        if not current_password:
            raise ValueError("Current password is required.")
        if not new_password or len(new_password) < 6:
            raise ValueError("New password must be at least 6 characters long.")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("User not found.")

            input_hash, _ = self._hash_password(current_password, row["salt"])
            if not hmac.compare_digest(input_hash, row["password_hash"]):
                raise ValueError("Current password is incorrect.")

            new_hash, new_salt = self._hash_password(new_password)
            new_token = secrets.token_hex(32)
            cursor.execute(
                "UPDATE users SET password_hash = ?, salt = ?, token = ? WHERE id = ?",
                (new_hash, new_salt, new_token, user_id),
            )
            conn.commit()

            updated = cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
            return self._serialize_user_row(updated, include_token=True)

    def delete_user_account(self, user_id: int, password: str) -> bool:
        """Permanently deletes a user account after password confirmation (protects last active Owner)."""
        if not password:
            raise ValueError("Please enter your current password to confirm account deletion.")

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("User not found.")

            input_hash, _ = self._hash_password(password, row["salt"])
            if not hmac.compare_digest(input_hash, row["password_hash"]):
                raise ValueError("Incorrect password. Account was not deleted.")

            if row["role"] == "Owner" and bool(row["is_active"]):
                cursor.execute("SELECT COUNT(*) FROM users WHERE role = 'Owner' AND is_active = 1")
                if int(cursor.fetchone()[0]) <= 1:
                    raise ValueError("Cannot delete the last active Owner account. Promote another Owner first.")

            cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
            return cursor.rowcount > 0

    def add_uploaded_document_record(
        self,
        user_id: int,
        doc_record: Dict[str, Any],
        profile_update: Dict[str, Any],
        max_records: int = 20,
    ) -> Dict[str, Any]:
        """Saves extracted marksheet/document metadata (no raw files) and syncs latest profile fields."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT profile_json FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("User not found.")

            existing_profile = json.loads(row["profile_json"]) if row["profile_json"] else {}
            docs = list(existing_profile.get("uploaded_documents") or [])
            docs.insert(0, doc_record)
            existing_profile.update(profile_update)
            existing_profile["uploaded_documents"] = docs[:max_records]

            cursor.execute("UPDATE users SET profile_json = ? WHERE id = ?", (json.dumps(existing_profile), user_id))
            conn.commit()
            return existing_profile

    def get_user_uploaded_documents(self, user_id: int) -> List[Dict[str, Any]]:
        """Returns the list of extracted document summaries saved in the user's profile."""
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT profile_json FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                return []

            profile = json.loads(row["profile_json"]) if row["profile_json"] else {}
            docs = profile.get("uploaded_documents")
            if isinstance(docs, list) and len(docs) > 0:
                return docs

            # Legacy fallback for accounts saved before uploaded_documents history was introduced
            if profile.get("marksheet_saved") or profile.get("marksheet_filename") or profile.get("marksheet_text"):
                return [{
                    "id": "legacy_current",
                    "filename": profile.get("marksheet_filename") or "Saved Marksheet",
                    "uploaded_at": profile.get("marksheet_uploaded_at") or "",
                    "source_type": profile.get("source_type") or "marksheet_upload",
                    "stream": profile.get("stream"),
                    "class12_marks": profile.get("class12_marks"),
                    "physics": profile.get("physics"),
                    "chemistry": profile.get("chemistry"),
                    "math": profile.get("math"),
                    "bio": profile.get("bio"),
                    "snippet": profile.get("marksheet_snippet") or "",
                    "text": profile.get("marksheet_text") or "",
                    "interests": profile.get("interests") or [],
                    "budget": profile.get("budget") or "",
                }]
            return []

    def remove_user_uploaded_document(self, user_id: int, doc_id: str) -> Dict[str, Any]:
        """Removes a single saved document record and resyncs latest marksheet fields for RAG."""
        if doc_id == "legacy_current":
            return self.clear_user_marksheet(user_id)

        marksheet_keys = {
            "stream",
            "class12_marks",
            "physics",
            "chemistry",
            "math",
            "bio",
            "marksheet_saved",
            "marksheet_filename",
            "marksheet_uploaded_at",
            "marksheet_snippet",
            "marksheet_text",
            "recommendations",
            "source_type",
        }
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT profile_json FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if not row:
                raise ValueError("User not found.")

            profile = json.loads(row["profile_json"]) if row["profile_json"] else {}
            docs = list(profile.get("uploaded_documents") or [])
            remaining = [d for d in docs if d.get("id") != doc_id]
            if len(remaining) == len(docs):
                raise ValueError("Document record not found.")

            profile["uploaded_documents"] = remaining
            if remaining:
                latest = remaining[0]
                profile["stream"] = latest.get("stream")
                profile["class12_marks"] = latest.get("class12_marks")
                profile["physics"] = latest.get("physics")
                profile["chemistry"] = latest.get("chemistry")
                profile["math"] = latest.get("math")
                profile["bio"] = latest.get("bio")
                profile["marksheet_saved"] = True
                profile["source_type"] = latest.get("source_type") or "marksheet_upload"
                profile["marksheet_filename"] = latest.get("filename") or "Saved Marksheet"
                profile["marksheet_uploaded_at"] = latest.get("uploaded_at") or ""
                profile["marksheet_snippet"] = latest.get("snippet") or ""
                profile["marksheet_text"] = latest.get("text") or ""
                if latest.get("interests") is not None:
                    profile["interests"] = latest.get("interests")
                if latest.get("budget"):
                    profile["budget"] = latest.get("budget")
            else:
                for k in marksheet_keys:
                    profile.pop(k, None)

            cursor.execute("UPDATE users SET profile_json = ? WHERE id = ?", (json.dumps(profile), user_id))
            conn.commit()
            return profile

    # -------------------------------------------------------------
    # Chat Session & History Methods (ChatGPT / Gemini style)
    # -------------------------------------------------------------
    def create_chat_session(self, user_id: int, title: str, persona: str = "Student", exam_context: Optional[str] = None, language: str = "en-IN") -> Dict[str, Any]:
        session_id = str(uuid.uuid4())
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO chat_sessions (id, user_id, title, persona, exam_context, language)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (session_id, user_id, title, persona, exam_context, language))
            conn.commit()

        return {
            "id": session_id,
            "user_id": user_id,
            "title": title,
            "persona": persona,
            "exam_context": exam_context,
            "language": language,
            "messages": []
        }

    def get_user_chat_sessions(self, user_id: int) -> List[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT s.*, 
                       (SELECT content FROM chat_messages WHERE session_id = s.id ORDER BY timestamp DESC LIMIT 1) as last_message,
                       (SELECT COUNT(*) FROM chat_messages WHERE session_id = s.id) as message_count
                FROM chat_sessions s
                WHERE s.user_id = ?
                ORDER BY s.updated_at DESC
            """, (user_id,))
            rows = cursor.fetchall()
            result = []
            for r in rows:
                result.append({
                    "id": r["id"],
                    "user_id": r["user_id"],
                    "title": r["title"],
                    "persona": r["persona"],
                    "exam_context": r["exam_context"],
                    "language": r["language"],
                    "created_at": r["created_at"],
                    "updated_at": r["updated_at"],
                    "last_message": r["last_message"],
                    "message_count": r["message_count"]
                })
            return result

    def get_chat_session(self, session_id: str, user_id: int) -> Optional[Dict[str, Any]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM chat_sessions WHERE id = ? AND user_id = ?", (session_id, user_id))
            session = cursor.fetchone()
            if not session:
                return None

            cursor.execute("""
                SELECT * FROM chat_messages 
                WHERE session_id = ? 
                ORDER BY id ASC
            """, (session_id,))
            msg_rows = cursor.fetchall()

            messages = []
            for m in msg_rows:
                messages.append({
                    "id": m["id"],
                    "sender": m["sender"],
                    "content": m["content"],
                    "sources": json.loads(m["sources_json"]) if m["sources_json"] else [],
                    "confidence": m["confidence"],
                    "is_faq": bool(m["is_faq"]),
                    "timestamp": m["timestamp"]
                })

            return {
                "id": session["id"],
                "user_id": session["user_id"],
                "title": session["title"],
                "persona": session["persona"],
                "exam_context": session["exam_context"],
                "language": session["language"],
                "created_at": session["created_at"],
                "updated_at": session["updated_at"],
                "messages": messages
            }

    def add_chat_message(self, session_id: str, user_id: int, sender: str, content: str, sources: Optional[List] = None, confidence: float = 0.0, is_faq: bool = False) -> Dict[str, Any]:
        sources_json = json.dumps(sources or [])
        with self.get_connection() as conn:
            cursor = conn.cursor()
            
            # Verify session ownership
            cursor.execute("SELECT * FROM chat_sessions WHERE id = ? AND user_id = ?", (session_id, user_id))
            session = cursor.fetchone()
            if not session:
                raise ValueError("Chat session not found or unauthorized.")

            cursor.execute("""
                INSERT INTO chat_messages (session_id, sender, content, sources_json, confidence, is_faq)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (session_id, sender, content, sources_json, confidence, 1 if is_faq else 0))
            msg_id = cursor.lastrowid

            # If this is the first message and title is generic, auto-generate title from query
            if session["title"] in ["New Topic", "Chat Session"] and sender == "user":
                new_title = content[:35] + "..." if len(content) > 35 else content
                cursor.execute("""
                    UPDATE chat_sessions 
                    SET title = ?, updated_at = CURRENT_TIMESTAMP 
                    WHERE id = ?
                """, (new_title, session_id))
            else:
                cursor.execute("""
                    UPDATE chat_sessions 
                    SET updated_at = CURRENT_TIMESTAMP 
                    WHERE id = ?
                """, (session_id,))

            conn.commit()

            return {
                "id": msg_id,
                "session_id": session_id,
                "sender": sender,
                "content": content,
                "sources": sources or [],
                "confidence": confidence,
                "is_faq": is_faq
            }

    def rename_chat_session(self, session_id: str, user_id: int, new_title: str) -> bool:
        new_title = new_title.strip()
        if not new_title:
            return False
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE chat_sessions 
                SET title = ?, updated_at = CURRENT_TIMESTAMP 
                WHERE id = ? AND user_id = ?
            """, (new_title, session_id, user_id))
            conn.commit()
            return cursor.rowcount > 0

    def delete_chat_session(self, session_id: str, user_id: int) -> bool:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM chat_sessions WHERE id = ? AND user_id = ?", (session_id, user_id))
            conn.commit()
            return cursor.rowcount > 0

    # -------------------------------------------------------------
    # Password Reset Verification Code Methods
    # -------------------------------------------------------------
    def _hash_reset_code(self, email: str, code: str) -> str:
        payload = f"{email.strip().lower()}:{code.strip()}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def create_password_reset_code(self, email: str, ttl_seconds: int = 900) -> Optional[Dict[str, Any]]:
        """Creates a one-time hashed 6-digit password reset code matched by email or username."""
        identifier = (email or "").strip().lower()
        now = int(time.time())
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, email, full_name, is_active FROM users WHERE LOWER(email) = ? OR (username IS NOT NULL AND LOWER(username) = ?)",
                (identifier, identifier)
            )
            user = cursor.fetchone()
            if not user:
                return None
            if "is_active" in user.keys() and not bool(user["is_active"]):
                return None

            resolved_email = user["email"].strip().lower()

            # Invalidate any previously issued unused codes for this user
            cursor.execute(
                "UPDATE password_reset_tokens SET used = 1 WHERE user_id = ? AND used = 0",
                (user["id"],)
            )

            code = f"{secrets.randbelow(1000000):06d}"
            code_hash = self._hash_reset_code(resolved_email, code)
            expires_at = now + ttl_seconds

            cursor.execute("""
                INSERT INTO password_reset_tokens (user_id, email, code_hash, expires_at, used, attempts, created_at)
                VALUES (?, ?, ?, ?, 0, 0, ?)
            """, (user["id"], resolved_email, code_hash, expires_at, now))
            conn.commit()

            return {
                "user_id": user["id"],
                "email": user["email"],
                "full_name": user["full_name"],
                "code": code,
                "expires_in_minutes": max(1, ttl_seconds // 60)
            }

    def invalidate_reset_codes(self, email: str) -> None:
        """Marks all unused reset codes for an email as used (e.g., if email delivery fails)."""
        normalized_email = email.strip().lower()
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE password_reset_tokens SET used = 1 WHERE email = ? AND used = 0",
                (normalized_email,)
            )
            conn.commit()

    def reset_password_with_code(self, email: str, code: str, new_password: str, max_attempts: int = 5) -> bool:
        """Verifies a one-time reset code (by email or username), updates password hash, and invalidates active login tokens."""
        identifier = (email or "").strip().lower()
        clean_code = (code or "").strip()

        if not identifier or not clean_code:
            raise ValueError("Email/username and verification code are required.")
        if not new_password or len(new_password) < 6:
            raise ValueError("New password must be at least 6 characters long.")

        now = int(time.time())
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, email FROM users WHERE LOWER(email) = ? OR (username IS NOT NULL AND LOWER(username) = ?)",
                (identifier, identifier)
            )
            user_row = cursor.fetchone()
            if not user_row:
                raise ValueError("Invalid or expired verification code. Please request a new code.")
            normalized_email = user_row["email"].strip().lower()

            cursor.execute("""
                SELECT * FROM password_reset_tokens
                WHERE email = ? AND used = 0
                ORDER BY id DESC
                LIMIT 1
            """, (normalized_email,))
            token_row = cursor.fetchone()
            if not token_row:
                raise ValueError("Invalid or expired verification code. Please request a new code.")

            if now > token_row["expires_at"]:
                cursor.execute("UPDATE password_reset_tokens SET used = 1 WHERE id = ?", (token_row["id"],))
                conn.commit()
                raise ValueError("Verification code has expired. Please request a new code.")

            if token_row["attempts"] >= max_attempts:
                cursor.execute("UPDATE password_reset_tokens SET used = 1 WHERE id = ?", (token_row["id"],))
                conn.commit()
                raise ValueError("Too many invalid attempts. Please request a new verification code.")

            expected_hash = token_row["code_hash"]
            input_hash = self._hash_reset_code(normalized_email, clean_code)

            if not hmac.compare_digest(expected_hash, input_hash):
                new_attempts = token_row["attempts"] + 1
                used_flag = 1 if new_attempts >= max_attempts else 0
                cursor.execute(
                    "UPDATE password_reset_tokens SET attempts = ?, used = ? WHERE id = ?",
                    (new_attempts, used_flag, token_row["id"])
                )
                conn.commit()
                if used_flag:
                    raise ValueError("Too many invalid attempts. Please request a new verification code.")
                raise ValueError("Invalid verification code. Please check your email and try again.")

            # Valid code: update password with fresh salt and revoke existing session token
            hashed_pwd, salt = self._hash_password(new_password)
            cursor.execute(
                "UPDATE users SET password_hash = ?, salt = ?, token = NULL WHERE id = ?",
                (hashed_pwd, salt, token_row["user_id"])
            )
            cursor.execute(
                "UPDATE password_reset_tokens SET used = 1 WHERE user_id = ? AND used = 0",
                (token_row["user_id"],)
            )
            conn.commit()
            return True

    # -------------------------------------------------------------
    # Admin Platform Analytics (Aggregate, Privacy-Safe)
    # -------------------------------------------------------------
    def get_admin_analytics(self) -> Dict[str, Any]:
        """
        Returns anonymized platform-wide metrics for Team/Admin dashboards:
        - Total created profiles broken down by role (Student, Parent, Owner, Editor)
        - Active querying profiles and count of profiles with saved marksheet metadata
        - Exam-wise query volume, session count, and unique querying profiles
        - Language breakdown of logged-in queries
        Guest sessions are excluded because they are never stored in SQLite.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            role_rows = cursor.execute(
                "SELECT role, COUNT(*) AS cnt FROM users GROUP BY role"
            ).fetchall()
            role_counts = {row["role"]: int(row["cnt"]) for row in role_rows}

            students = role_counts.get("Student", 0)
            parents = role_counts.get("Parent", 0)
            team_owners = role_counts.get("Owner", 0)
            team_editors = role_counts.get("Editor", 0)
            total_profiles = sum(role_counts.values())
            learners_total = students + parents

            # Count profiles that have saved marksheet metadata (boolean check only, never read content out)
            profile_rows = cursor.execute("SELECT profile_json FROM users").fetchall()
            with_marksheet = 0
            for prow in profile_rows:
                raw_json = prow["profile_json"]
                if not raw_json:
                    continue
                try:
                    pdata = json.loads(raw_json)
                    if isinstance(pdata, dict) and (
                        pdata.get("marksheet_summary")
                        or pdata.get("marksheet_extracted_text")
                        or pdata.get("extracted_marks")
                        or pdata.get("subjects")
                    ):
                        with_marksheet += 1
                except Exception:
                    continue

            total_sessions = int(
                cursor.execute("SELECT COUNT(*) FROM chat_sessions").fetchone()[0]
            )
            total_user_queries = int(
                cursor.execute(
                    "SELECT COUNT(*) FROM chat_messages WHERE sender = 'user'"
                ).fetchone()[0]
            )
            active_profiles = int(
                cursor.execute(
                    """
                    SELECT COUNT(DISTINCT s.user_id)
                    FROM chat_messages m
                    JOIN chat_sessions s ON s.id = m.session_id
                    WHERE m.sender = 'user'
                    """
                ).fetchone()[0]
            )

            exam_rows = cursor.execute(
                """
                SELECT
                    COALESCE(NULLIF(TRIM(s.exam_context), ''), 'General / Unspecified') AS exam,
                    COUNT(m.id) AS query_count,
                    COUNT(DISTINCT s.id) AS session_count,
                    COUNT(DISTINCT s.user_id) AS unique_profiles
                FROM chat_messages m
                JOIN chat_sessions s ON s.id = m.session_id
                WHERE m.sender = 'user'
                GROUP BY exam
                ORDER BY query_count DESC, unique_profiles DESC, exam ASC
                """
            ).fetchall()

            exams = []
            for row in exam_rows:
                q_cnt = int(row["query_count"])
                share = round((q_cnt / total_user_queries) * 100, 1) if total_user_queries > 0 else 0.0
                exams.append({
                    "exam": row["exam"],
                    "query_count": q_cnt,
                    "session_count": int(row["session_count"]),
                    "unique_profiles": int(row["unique_profiles"]),
                    "share_percent": share,
                })

            lang_rows = cursor.execute(
                """
                SELECT
                    COALESCE(NULLIF(TRIM(s.language), ''), 'en-IN') AS language,
                    COUNT(m.id) AS query_count
                FROM chat_messages m
                JOIN chat_sessions s ON s.id = m.session_id
                WHERE m.sender = 'user'
                GROUP BY language
                ORDER BY query_count DESC
                """
            ).fetchall()
            languages = [
                {"language": row["language"], "query_count": int(row["query_count"])}
                for row in lang_rows
            ]

            top_exam = exams[0]["exam"] if exams else None
            top_exam_queries = exams[0]["query_count"] if exams else 0

            return {
                "profiles": {
                    "total": total_profiles,
                    "learners_total": learners_total,
                    "students": students,
                    "parents": parents,
                    "team_owners": team_owners,
                    "team_editors": team_editors,
                    "active_profiles": active_profiles,
                    "with_marksheet": with_marksheet,
                },
                "queries": {
                    "total_user_queries": total_user_queries,
                    "total_sessions": total_sessions,
                    "top_exam": top_exam,
                    "top_exam_queries": top_exam_queries,
                    "distinct_exams_queried": len(exams),
                },
                "exams": exams,
                "languages": languages,
                "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }
