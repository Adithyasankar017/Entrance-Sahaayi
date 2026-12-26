import asyncio
import io
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from fastapi import HTTPException, UploadFile

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

import backend.app as app_module
from database import DatabaseManager


class TestProfileManagement(unittest.TestCase):
    def setUp(self):
        self.tmp_db_fd, self.tmp_db_path = tempfile.mkstemp(suffix=".db")
        self.db = DatabaseManager(db_path=self.tmp_db_path)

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

    def test_update_account_details_and_uniqueness_checks(self):
        user1 = self.db.register_user(
            email="rahul@example.com",
            password="password123",
            full_name="Rahul Nair",
            role="Student",
            profile_data={"stream": "PCM"},
        )
        user2 = self.db.register_user(
            email="ananya@example.com",
            password="password123",
            full_name="Ananya Menon",
            role="Student",
            username="ananya_m",
        )

        with patch.object(app_module, "db", self.db):
            # Requires authentication
            with self.assertRaises(HTTPException) as ctx:
                app_module.update_account(
                    app_module.UpdateAccountRequest(full_name="No Auth"),
                    x_user_token=None,
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 401)

            # Duplicate email rejected
            with self.assertRaises(HTTPException) as ctx:
                app_module.update_account(
                    app_module.UpdateAccountRequest(email=user2["email"]),
                    x_user_token=user1["token"],
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 400)

            # Duplicate username rejected
            with self.assertRaises(HTTPException) as ctx:
                app_module.update_account(
                    app_module.UpdateAccountRequest(username="ANANYA_M"),
                    x_user_token=user1["token"],
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 400)

            # Valid update persists full_name, username, email, and stream
            res = app_module.update_account(
                app_module.UpdateAccountRequest(
                    full_name="Rahul K Nair",
                    username="rahul.nair",
                    email="rahul.new@example.com",
                    stream="PCMB",
                ),
                x_user_token=user1["token"],
                authorization=None,
            )
            self.assertEqual(res["user"]["full_name"], "Rahul K Nair")
            self.assertEqual(res["user"]["username"], "rahul.nair")
            self.assertEqual(res["user"]["email"], "rahul.new@example.com")
            self.assertEqual(res["user"]["profile"]["stream"], "PCMB")

            # Can log in with new username and new email
            auth_by_user = self.db.authenticate_user("rahul.nair", "password123")
            self.assertEqual(auth_by_user["id"], user1["id"])
            auth_by_email = self.db.authenticate_user("rahul.new@example.com", "password123")
            self.assertEqual(auth_by_email["id"], user1["id"])

    def test_change_password_and_token_rotation(self):
        user = self.db.register_user(
            email="pwd@example.com",
            password="oldpassword",
            full_name="Meera Pillai",
            role="Parent",
        )
        old_token = user["token"]

        with patch.object(app_module, "db", self.db):
            # Wrong current password rejected
            with self.assertRaises(HTTPException) as ctx:
                app_module.change_password(
                    app_module.ChangePasswordRequest(current_password="wrong", new_password="newpassword1"),
                    x_user_token=old_token,
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 400)

            # Short new password rejected
            with self.assertRaises(HTTPException) as ctx:
                app_module.change_password(
                    app_module.ChangePasswordRequest(current_password="oldpassword", new_password="123"),
                    x_user_token=old_token,
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 400)

            # Valid change rotates token and updates password
            res = app_module.change_password(
                app_module.ChangePasswordRequest(current_password="oldpassword", new_password="newpassword1"),
                x_user_token=old_token,
                authorization=None,
            )
            new_token = res["user"]["token"]
            self.assertNotEqual(new_token, old_token)
            self.assertIsNone(self.db.get_user_by_token(old_token))
            self.assertIsNotNone(self.db.get_user_by_token(new_token))

            with self.assertRaises(ValueError):
                self.db.authenticate_user("pwd@example.com", "oldpassword")
            authed = self.db.authenticate_user("pwd@example.com", "newpassword1")
            self.assertEqual(authed["id"], user["id"])

    def test_delete_account_cascades_and_protects_last_owner(self):
        owner = self.db.create_team_member(
            username="owner_one",
            email="owner@example.com",
            password="ownerpassword",
            full_name="Project Owner",
            role="Owner",
        )
        owner_auth = self.db.authenticate_user("owner_one", "ownerpassword")

        student = self.db.register_user(
            email="bye@example.com",
            password="studentpassword",
            full_name="Temporary Student",
            role="Student",
        )
        sess = self.db.create_chat_session(student["id"], "Test Topic", persona="Student")
        self.db.add_chat_message(sess["id"], student["id"], "user", "Hello")

        with patch.object(app_module, "db", self.db):
            # Last active Owner cannot be deleted
            with self.assertRaises(HTTPException) as ctx:
                app_module.delete_account(
                    app_module.DeleteAccountRequest(password="ownerpassword"),
                    x_user_token=owner_auth["token"],
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 400)
            self.assertIn("last active Owner", ctx.exception.detail)

            # Wrong password rejected for student
            with self.assertRaises(HTTPException) as ctx:
                app_module.delete_account(
                    app_module.DeleteAccountRequest(password="wrongpassword"),
                    x_user_token=student["token"],
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 400)

            # Valid deletion succeeds and cascades sessions/messages
            res = app_module.delete_account(
                app_module.DeleteAccountRequest(password="studentpassword"),
                x_user_token=student["token"],
                authorization=None,
            )
            self.assertIn("permanently deleted", res["message"])
            self.assertIsNone(self.db.get_user_by_token(student["token"]))
            self.assertEqual(self.db.get_user_chat_sessions(student["id"]), [])
            with self.assertRaises(ValueError):
                self.db.authenticate_user("bye@example.com", "studentpassword")

    def test_uploaded_documents_history_and_removal(self):
        user = self.db.register_user("docs@example.com", "pass123", "Asha Varma", "Student")
        temp_dir = os.path.join(app_module.DATA_DIR, "temp_marksheets")
        before_files = set(os.listdir(temp_dir)) if os.path.exists(temp_dir) else set()

        with patch.object(app_module, "db", self.db):
            up1 = UploadFile(
                filename="plus_two_first.txt",
                file=io.BytesIO(b"Physics: 80\nChemistry: 78\nMathematics: 82\nTotal: 80.0%"),
            )
            up2 = UploadFile(
                filename="plus_two_improved.txt",
                file=io.BytesIO(b"Physics: 92\nChemistry: 89\nMathematics: 95\nTotal: 92.0%"),
            )
            asyncio.run(app_module.upload_marksheet(file=up1, interests="Engineering", budget="Govt / Merit", x_user_token=user["token"]))
            asyncio.run(app_module.upload_marksheet(file=up2, interests="AI", budget="Govt / Merit", x_user_token=user["token"]))

            # Raw uploaded files must not remain on disk
            after_files = set(os.listdir(temp_dir)) if os.path.exists(temp_dir) else set()
            self.assertEqual(before_files, after_files)

            docs_res = app_module.get_my_documents(x_user_token=user["token"], authorization=None)
            docs = docs_res["documents"]
            self.assertEqual(len(docs), 2)
            self.assertEqual(docs[0]["filename"], "plus_two_improved.txt")
            self.assertEqual(docs[1]["filename"], "plus_two_first.txt")

            # Remove newest document -> RAG fields resync to previous document
            del_res = app_module.delete_my_document(docs[0]["id"], x_user_token=user["token"], authorization=None)
            self.assertEqual(len(del_res["documents"]), 1)
            self.assertEqual(del_res["profile"]["marksheet_filename"], "plus_two_first.txt")

            # Remove remaining document -> marksheet fields cleared cleanly
            del_res2 = app_module.delete_my_document(docs[1]["id"], x_user_token=user["token"], authorization=None)
            self.assertEqual(len(del_res2["documents"]), 0)
            self.assertNotIn("marksheet_filename", del_res2["profile"])

    def test_legacy_single_marksheet_and_team_kb_docs(self):
        legacy = self.db.register_user(
            email="legacy@example.com",
            password="pass123",
            full_name="Legacy User",
            role="Student",
            profile_data={
                "marksheet_saved": True,
                "marksheet_filename": "old_board.pdf",
                "stream": "PCB",
                "class12_marks": 87.5,
                "marksheet_text": "Biology 90 Physics 85",
            },
        )
        owner = self.db.create_team_member("kb_owner", "kbowner@example.com", "pass123", "KB Owner", "Owner")
        owner_auth = self.db.authenticate_user("kb_owner", "pass123")

        with patch.object(app_module, "db", self.db):
            legacy_docs = app_module.get_my_documents(x_user_token=legacy["token"], authorization=None)
            self.assertEqual(len(legacy_docs["documents"]), 1)
            self.assertEqual(legacy_docs["documents"][0]["id"], "legacy_current")
            self.assertEqual(legacy_docs["documents"][0]["filename"], "old_board.pdf")

            owner_docs = app_module.get_my_documents(x_user_token=owner_auth["token"], authorization=None)
            self.assertIn("kb_documents", owner_docs)


if __name__ == "__main__":
    unittest.main()
