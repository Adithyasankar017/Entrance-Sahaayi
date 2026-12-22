import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from fastapi import HTTPException

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from database import DatabaseManager


class TestTeamRBAC(unittest.TestCase):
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

    def test_owner_setup_two_editors_and_strict_permissions(self):
        import backend.app as app_module

        with patch.object(app_module, "db", self.db):
            # 1. Initially no owner exists
            self.assertFalse(app_module.admin_setup_status()["has_owner"])

            # 2. Wrong setup passcode rejected
            with self.assertRaises(HTTPException) as ctx:
                app_module.setup_owner_account(app_module.SetupOwnerRequest(
                    setup_key="wrong",
                    username="lead_owner",
                    email="owner@example.com",
                    full_name="Lead Owner",
                    password="ownerpassword1",
                ))
            self.assertEqual(ctx.exception.status_code, 403)

            # 3. Create Owner account
            setup_res = app_module.setup_owner_account(app_module.SetupOwnerRequest(
                setup_key=app_module.ADMIN_PASSCODE,
                username="lead_owner",
                email="owner@example.com",
                full_name="Lead Owner",
                password="ownerpassword1",
            ))
            owner_token = setup_res["user"]["token"]
            self.assertEqual(setup_res["user"]["role"], "Owner")
            self.assertTrue(app_module.admin_setup_status()["has_owner"])

            # 4. Second setup-owner attempt is blocked
            with self.assertRaises(HTTPException) as ctx:
                app_module.setup_owner_account(app_module.SetupOwnerRequest(
                    setup_key=app_module.ADMIN_PASSCODE,
                    username="hacker",
                    email="hacker@example.com",
                    full_name="Hacker",
                    password="password123",
                ))
            self.assertEqual(ctx.exception.status_code, 403)

            # 5. Owner creates 2 limited Editor teammate accounts
            ed1 = app_module.create_team_account(
                app_module.CreateTeamMemberRequest(
                    username="teammate_one",
                    email="mate1@example.com",
                    full_name="Teammate One",
                    password="mate1password",
                    role="Editor",
                ),
                x_user_token=owner_token,
                authorization=None,
            )["member"]
            ed2 = app_module.create_team_account(
                app_module.CreateTeamMemberRequest(
                    username="teammate_two",
                    email="mate2@example.com",
                    full_name="Teammate Two",
                    password="mate2password",
                    role="Editor",
                ),
                x_user_token=owner_token,
                authorization=None,
            )["member"]

            # 6. Teammate can log in using username OR email
            ed1_by_user = self.db.authenticate_user("teammate_one", "mate1password")
            ed1_by_email = self.db.authenticate_user("mate1@example.com", "mate1password")
            self.assertEqual(ed1_by_user["id"], ed1["id"])
            self.assertEqual(ed1_by_email["id"], ed1["id"])
            ed1_token = ed1_by_email["token"]

            # 7. Editor CAN access content endpoints (verify_admin passes)
            auth_info = app_module.verify_admin(x_admin_key=None, x_user_token=ed1_token, authorization=None)
            self.assertEqual(auth_info["role"], "Editor")

            # 8. Editor CANNOT access Owner-only team management endpoints (403 Forbidden)
            with self.assertRaises(HTTPException) as ctx:
                app_module.list_team_accounts(x_user_token=ed1_token, authorization=None)
            self.assertEqual(ctx.exception.status_code, 403)

            with self.assertRaises(HTTPException) as ctx:
                app_module.delete_team_account(ed2["id"], x_user_token=ed1_token, authorization=None)
            self.assertEqual(ctx.exception.status_code, 403)

            # 9. Student CANNOT access content or team endpoints
            student = self.db.register_user("stud@example.com", "studpass123", "Student User", "Student")
            with self.assertRaises(HTTPException) as ctx:
                app_module.verify_admin(x_admin_key=None, x_user_token=student["token"], authorization=None)
            self.assertEqual(ctx.exception.status_code, 403)

            # 10. Deactivating Editor revokes token & blocks login
            app_module.update_team_account(
                ed1["id"],
                app_module.UpdateTeamMemberRequest(is_active=False),
                x_user_token=owner_token,
                authorization=None,
            )
            self.assertIsNone(self.db.get_user_by_token(ed1_token))
            with self.assertRaises(ValueError):
                self.db.authenticate_user("teammate_one", "mate1password")

            # 11. Last active Owner cannot be deleted or deactivated
            owner_id = setup_res["user"]["id"]
            with self.assertRaises(HTTPException) as ctx:
                app_module.delete_team_account(owner_id, x_user_token=owner_token, authorization=None)
            self.assertEqual(ctx.exception.status_code, 400)

            with self.assertRaises(HTTPException) as ctx:
                app_module.update_team_account(
                    owner_id,
                    app_module.UpdateTeamMemberRequest(is_active=False),
                    x_user_token=owner_token,
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 400)

    def test_forgot_password_via_username_sends_to_connected_email(self):
        import backend.app as app_module

        self.db.create_team_member(
            username="editor_reset",
            email="editor.real@example.com",
            password="oldpassword1",
            full_name="Editor Reset",
            role="Editor",
        )
        captured = []

        def fake_send(to_email, full_name, code, expires_in_minutes=15):
            captured.append({"to_email": to_email, "code": code})
            return {"sent": True, "mode": "smtp"}

        with patch.object(app_module, "db", self.db), \
             patch.object(app_module, "is_smtp_configured", return_value=True), \
             patch.object(app_module, "send_password_reset_email", side_effect=fake_send):
            app_module.forgot_password(app_module.ForgotPasswordRequest(email="editor_reset"))
            self.assertEqual(len(captured), 1)
            self.assertEqual(captured[0]["to_email"], "editor.real@example.com")

            # Reset password using username + emailed code
            res = app_module.reset_password(app_module.ResetPasswordRequest(
                email="editor_reset",
                code=captured[0]["code"],
                new_password="newpassword99",
            ))
            self.assertIn("successfully", res["message"].lower())
            logged_in = self.db.authenticate_user("editor_reset", "newpassword99")
            self.assertEqual(logged_in["role"], "Editor")


if __name__ == "__main__":
    unittest.main()
