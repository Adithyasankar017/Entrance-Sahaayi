import os
import sys
import io
import asyncio
import unittest
import tempfile
from unittest.mock import patch
from fastapi import HTTPException, UploadFile

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from database import DatabaseManager
from rag_engine import RAGSystem

class TestUserAuthAndHistory(unittest.TestCase):

    def setUp(self):
        # Use temporary file database for tests
        self.tmp_db_fd, self.tmp_db_path = tempfile.mkstemp(suffix=".db")
        self.db = DatabaseManager(db_path=self.tmp_db_path)
        self.data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
        self.rag = RAGSystem(data_dir=self.data_dir)

    def tearDown(self):
        try:
            os.close(self.tmp_db_fd)
        except Exception:
            pass
        if os.path.exists(self.tmp_db_path):
            try:
                os.remove(self.tmp_db_path)
            except Exception:
                pass

    def test_user_registration_and_authentication(self):
        # 1. Register User
        user = self.db.register_user(
            email="teststudent@example.com",
            password="securepassword123",
            full_name="Ananya Nair",
            role="Student",
            profile_data={"stream": "PCM", "class12_marks": 88.5}
        )
        self.assertIsNotNone(user["token"])
        self.assertEqual(user["email"], "teststudent@example.com")
        self.assertEqual(user["full_name"], "Ananya Nair")

        # 2. Duplicate Registration should fail
        with self.assertRaises(ValueError):
            self.db.register_user("teststudent@example.com", "pass", "Duplicate", "Student")

        # 3. Authenticate with correct credentials
        auth_user = self.db.authenticate_user("teststudent@example.com", "securepassword123")
        self.assertEqual(auth_user["id"], user["id"])
        self.assertEqual(auth_user["profile"]["stream"], "PCM")

        # 4. Authenticate with wrong password should fail
        with self.assertRaises(ValueError):
            self.db.authenticate_user("teststudent@example.com", "wrongpass")

        # 5. Get user by token
        token_user = self.db.get_user_by_token(auth_user["token"])
        self.assertIsNotNone(token_user)
        self.assertEqual(token_user["email"], "teststudent@example.com")

    def test_user_profile_updates(self):
        user = self.db.register_user("parent@example.com", "pass123", "Rajesh Sharma", "Parent")
        updated_profile = self.db.update_user_profile(user["id"], {"budget": "Govt / Merit", "interests": ["Medicine"]})
        self.assertEqual(updated_profile["budget"], "Govt / Merit")

        fetched_user = self.db.get_user_by_token(user["token"])
        self.assertEqual(fetched_user["profile"]["interests"], ["Medicine"])

    def test_chat_session_history_and_persistence(self):
        user = self.db.register_user("history@example.com", "pass123", "Karthik Kumar", "Student")

        # 1. Create chat session topic
        session = self.db.create_chat_session(
            user_id=user["id"],
            title="KEAM Rank & Syllabus Query",
            persona="Student",
            exam_context="KEAM"
        )
        session_id = session["id"]
        self.assertIsNotNone(session_id)

        # 2. Add user query and bot response
        self.db.add_chat_message(session_id, user["id"], "user", "What is the KEAM rank formula?")
        self.db.add_chat_message(session_id, user["id"], "bot", "KEAM uses 50:50 weightage between entrance score and Class 12 PCM marks.")

        # 3. Retrieve session with messages
        fetched_session = self.db.get_chat_session(session_id, user["id"])
        self.assertIsNotNone(fetched_session)
        self.assertEqual(len(fetched_session["messages"]), 2)
        self.assertEqual(fetched_session["messages"][0]["content"], "What is the KEAM rank formula?")

        # 4. List user sessions
        user_sessions = self.db.get_user_chat_sessions(user["id"])
        self.assertEqual(len(user_sessions), 1)
        self.assertEqual(user_sessions[0]["id"], session_id)

        # 5. Rename session
        success_rename = self.db.rename_chat_session(session_id, user["id"], "KEAM 2026 Guidance")
        self.assertTrue(success_rename)
        updated_session = self.db.get_chat_session(session_id, user["id"])
        self.assertEqual(updated_session["title"], "KEAM 2026 Guidance")

        # 6. Delete session
        success_delete = self.db.delete_chat_session(session_id, user["id"])
        self.assertTrue(success_delete)
        self.assertEqual(len(self.db.get_user_chat_sessions(user["id"])), 0)

    def test_rag_query_with_conversational_history(self):
        history = [
            {"sender": "user", "content": "Tell me about KEAM entrance exam."},
            {"sender": "bot", "content": "KEAM is conducted by CEE Kerala for engineering and pharmacy admissions."}
        ]
        # Multi-turn follow up query
        res = self.rag.query("What is its eligibility criteria?", persona="Student", exam_context="KEAM", history=history)
        self.assertIsNotNone(res["answer"])
        self.assertIn("KEAM", res["answer"])

    def test_clear_user_marksheet(self):
        user = self.db.register_user(
            email="clear@example.com",
            password="pass123",
            full_name="Meera Nair",
            role="Student",
            profile_data={
                "stream": "PCB",
                "class12_marks": 84.0,
                "physics": 82.0,
                "bio": 88.0,
                "marksheet_saved": True,
                "marksheet_filename": "plus_two.pdf",
                "marksheet_text": "Physics 82 Biology 88 Total 84%",
                "interests": ["Medicine"],
                "budget": "Govt / Merit",
            }
        )
        cleaned = self.db.clear_user_marksheet(user["id"])
        self.assertNotIn("stream", cleaned)
        self.assertNotIn("marksheet_text", cleaned)
        self.assertNotIn("marksheet_saved", cleaned)
        self.assertEqual(cleaned.get("interests"), ["Medicine"])

    def test_rag_uses_user_profile_for_logged_in_and_not_guest(self):
        profile = {
            "stream": "PCM",
            "class12_marks": 86.0,
            "physics": 88.0,
            "chemistry": 84.0,
            "math": 90.0,
            "marksheet_saved": True,
            "marksheet_filename": "board_marks.txt",
            "marksheet_snippet": "Physics: 88 Chemistry: 84 Mathematics: 90 Total: 86%",
            "marksheet_text": "Physics: 88 Chemistry: 84 Mathematics: 90 Total: 86%",
        }
        # 1. Direct marksheet question uses profile
        direct_res = self.rag.query("What are my marks from my marksheet?", persona="Student", user_profile=profile)
        self.assertTrue(direct_res.get("used_profile"))
        self.assertIn("86.0%", direct_res["answer"])
        self.assertIn("PCM", direct_res["answer"])
        self.assertIn("Physics: 88.0%", direct_res["answer"])

        # 2. Eligibility follow-up attaches personalized comparison note
        elig_res = self.rag.query("Am I eligible for JEE Main?", persona="Student", exam_context="JEE Main", user_profile=profile)
        self.assertTrue(elig_res.get("used_profile"))
        self.assertIn("Personalized Note", elig_res["answer"])
        self.assertIn("86.0%", elig_res["answer"])

        # 3. Guest (no profile) gets brochure answer with no personalized note
        guest_res = self.rag.query("Am I eligible for JEE Main?", persona="Student", exam_context="JEE Main", user_profile=None)
        self.assertFalse(guest_res.get("used_profile"))
        self.assertNotIn("Personalized Note", guest_res["answer"])

    def test_marksheet_upload_persists_only_extracted_data_for_logged_in_users(self):
        import backend.app as app_module

        user = self.db.register_user("uploaduser@example.com", "pass123", "Devika Menon", "Parent")
        content = b"Physics: 91\nChemistry: 87\nMathematics: 94\nTotal: 90.5%"
        temp_dir = os.path.join(app_module.DATA_DIR, "temp_marksheets")
        before_files = set(os.listdir(temp_dir)) if os.path.exists(temp_dir) else set()

        with patch.object(app_module, "db", self.db):
            # 1. Guest upload -> NOT saved to DB
            guest_up = UploadFile(filename="guest_sheet.txt", file=io.BytesIO(content))
            guest_res = asyncio.run(app_module.upload_marksheet(file=guest_up, interests="AI", budget="Govt / Merit"))
            self.assertFalse(guest_res["saved_to_profile"])
            self.assertEqual(self.db.get_user_by_token(user["token"])["profile"], {})

            # 2. Logged-in upload -> extracted marks & text saved to profile_json, raw file deleted
            user_up = UploadFile(filename="child_marksheet.txt", file=io.BytesIO(content))
            user_res = asyncio.run(app_module.upload_marksheet(
                file=user_up,
                interests="Engineering, AI",
                budget="Govt / Merit",
                x_user_token=user["token"]
            ))
            self.assertTrue(user_res["saved_to_profile"])

            saved_profile = self.db.get_user_by_token(user["token"])["profile"]
            self.assertEqual(saved_profile["stream"], "PCM")
            self.assertAlmostEqual(saved_profile["class12_marks"], 90.5, delta=0.5)
            self.assertEqual(saved_profile["physics"], 91.0)
            self.assertEqual(saved_profile["math"], 94.0)
            self.assertEqual(saved_profile["marksheet_filename"], "child_marksheet.txt")
            self.assertIn("Mathematics: 94", saved_profile["marksheet_text"])

            after_files = set(os.listdir(temp_dir)) if os.path.exists(temp_dir) else set()
            self.assertEqual(before_files, after_files)

            # 3. Logged-in chat automatically uses the saved marksheet
            chat_res = app_module.chat_endpoint(
                app_module.ChatRequest(query="What are my child's marks?", persona="Parent"),
                x_user_token=user["token"]
            )
            self.assertTrue(chat_res.get("used_profile"))
            self.assertIn("90.5%", chat_res["answer"])
            self.assertIn("PCM", chat_res["answer"])

            # 4. Delete marksheet requires auth and clears saved data
            with self.assertRaises(HTTPException) as ctx:
                app_module.clear_saved_marksheet(x_user_token=None, authorization=None)
            self.assertEqual(ctx.exception.status_code, 401)

            app_module.clear_saved_marksheet(x_user_token=user["token"], authorization=None)
            cleared_profile = self.db.get_user_by_token(user["token"])["profile"]
            self.assertNotIn("marksheet_text", cleared_profile)
            self.assertNotIn("class12_marks", cleared_profile)

    def test_forgot_password_email_reset_flow(self):
        import backend.app as app_module

        user = self.db.register_user("resetuser@example.com", "oldpass123", "Arjun Menon", "Student")
        old_token = user["token"]
        captured_emails = []

        def fake_send_email(to_email, full_name, code, expires_in_minutes=15):
            captured_emails.append({
                "to_email": to_email,
                "full_name": full_name,
                "code": code,
                "expires_in_minutes": expires_in_minutes,
            })
            return {"sent": True, "mode": "smtp"}

        with patch.object(app_module, "db", self.db), \
             patch.object(app_module, "is_smtp_configured", return_value=True), \
             patch.object(app_module, "send_password_reset_email", side_effect=fake_send_email):

            # 1. Unknown email returns generic response and sends no email
            unknown_res = app_module.forgot_password(app_module.ForgotPasswordRequest(email="nobody@example.com"))
            self.assertTrue(unknown_res["email_configured"])
            self.assertEqual(len(captured_emails), 0)

            # 2. Existing email sends code and does NOT leak code in HTTP response
            req_res = app_module.forgot_password(app_module.ForgotPasswordRequest(email="resetuser@example.com"))
            self.assertTrue(req_res["email_configured"])
            self.assertEqual(req_res["message"], unknown_res["message"])
            self.assertEqual(len(captured_emails), 1)
            sent_code = captured_emails[0]["code"]
            self.assertEqual(len(sent_code), 6)
            self.assertNotIn(sent_code, req_res["message"])

            # 3. Verify plaintext code is NOT stored in SQLite
            with self.db.get_connection() as conn:
                row = conn.execute("SELECT code_hash FROM password_reset_tokens WHERE email = ?", ("resetuser@example.com",)).fetchone()
                self.assertIsNotNone(row)
                self.assertNotEqual(row["code_hash"], sent_code)

            # 4. Wrong code is rejected
            with self.assertRaises(HTTPException) as ctx:
                app_module.reset_password(app_module.ResetPasswordRequest(
                    email="resetuser@example.com",
                    code="000000" if sent_code != "000000" else "999999",
                    new_password="newpass456"
                ))
            self.assertEqual(ctx.exception.status_code, 400)

            # 5. Valid code resets password and revokes old login token
            reset_res = app_module.reset_password(app_module.ResetPasswordRequest(
                email="resetuser@example.com",
                code=sent_code,
                new_password="newpass456"
            ))
            self.assertIn("successfully", reset_res["message"].lower())
            self.assertIsNone(self.db.get_user_by_token(old_token))

            # 6. Same code cannot be reused
            with self.assertRaises(HTTPException) as ctx:
                app_module.reset_password(app_module.ResetPasswordRequest(
                    email="resetuser@example.com",
                    code=sent_code,
                    new_password="anotherpass789"
                ))
            self.assertEqual(ctx.exception.status_code, 400)

            # 7. Old password fails, new password succeeds
            with self.assertRaises(ValueError):
                self.db.authenticate_user("resetuser@example.com", "oldpass123")
            logged_in = self.db.authenticate_user("resetuser@example.com", "newpass456")
            self.assertEqual(logged_in["email"], "resetuser@example.com")

    def test_forgot_password_unconfigured_and_expiry_and_attempts(self):
        import backend.app as app_module

        self.db.register_user("parentreset@example.com", "pass123", "Latha Nair", "Parent")

        # 1. Unconfigured SMTP reports email_configured=False without leaking code
        with patch.object(app_module, "db", self.db), \
             patch.object(app_module, "is_smtp_configured", return_value=False), \
             patch.object(app_module, "send_password_reset_email", return_value={"sent": False, "mode": "not_configured"}):
            res = app_module.forgot_password(app_module.ForgotPasswordRequest(email="parentreset@example.com"))
            self.assertFalse(res["email_configured"])
            self.assertIn("SMTP", res["message"])

        # 2. Expired code is rejected
        expired_info = self.db.create_password_reset_code("parentreset@example.com", ttl_seconds=-10)
        with self.assertRaises(ValueError) as ctx:
            self.db.reset_password_with_code("parentreset@example.com", expired_info["code"], "newpass123")
        self.assertIn("expired", str(ctx.exception).lower())

        # 3. Max invalid attempts locks out the code
        valid_info = self.db.create_password_reset_code("parentreset@example.com", ttl_seconds=600)
        wrong_code = "111111" if valid_info["code"] != "111111" else "222222"
        for _ in range(5):
            with self.assertRaises(ValueError):
                self.db.reset_password_with_code("parentreset@example.com", wrong_code, "newpass123")
        with self.assertRaises(ValueError):
            self.db.reset_password_with_code("parentreset@example.com", valid_info["code"], "newpass123")

        # 4. SMTP failure invalidates the code and returns 500
        with patch.object(app_module, "db", self.db), \
             patch.object(app_module, "is_smtp_configured", return_value=True), \
             patch.object(app_module, "send_password_reset_email", side_effect=RuntimeError("SMTP down")):
            with self.assertRaises(HTTPException) as ctx:
                app_module.forgot_password(app_module.ForgotPasswordRequest(email="parentreset@example.com"))
            self.assertEqual(ctx.exception.status_code, 500)

if __name__ == "__main__":
    unittest.main()
