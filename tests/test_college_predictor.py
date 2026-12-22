import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from fastapi import HTTPException

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "backend")))

from college_predictor import get_predictor_metadata, predict_colleges
from database import DatabaseManager


class TestCollegePredictor(unittest.TestCase):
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

    def test_metadata_contains_supported_exams_and_categories(self):
        meta = get_predictor_metadata()
        self.assertIn("KEAM", meta["exams"])
        self.assertIn("JEE Main", meta["exams"])
        self.assertIn("NEET-UG", meta["exams"])
        self.assertIn("General", meta["categories"])
        self.assertIn("OBC", meta["categories"])
        self.assertGreater(meta["total_entries"], 30)
        self.assertTrue(meta["disclaimer"])

    def test_predict_keam_safe_target_reach_classification(self):
        res = predict_colleges(exam="KEAM", rank=1800, category="General")
        self.assertGreater(res["summary"]["total"], 0)
        self.assertEqual(
            res["summary"]["total"],
            res["summary"]["safe_count"] + res["summary"]["target_count"] + res["summary"]["reach_count"],
        )
        # Verify ordering: reach -> target -> safe
        tier_rank = {"reach": 0, "target": 1, "safe": 2}
        tiers = [tier_rank[p["chance_tier"]] for p in res["predictions"]]
        self.assertEqual(tiers, sorted(tiers))
        self.assertIn("CEE Kerala", res["counselling_tip"])

    def test_predict_respects_category_and_branch_filters(self):
        gen_res = predict_colleges(exam="JEE Main", rank=8000, category="General", branch="B.Tech Computer Science & Engineering")
        obc_res = predict_colleges(exam="JEE Main", rank=8000, category="OBC", branch="B.Tech Computer Science & Engineering")
        # OBC closing ranks are generally wider, so OBC should include at least as many colleges
        self.assertGreaterEqual(obc_res["summary"]["total"], gen_res["summary"]["total"])
        for row in obc_res["predictions"]:
            self.assertEqual(row["branch"], "B.Tech Computer Science & Engineering")
            self.assertEqual(row["category"], "OBC")

    def test_predict_neet_and_invalid_rank_validation(self):
        neet_res = predict_colleges(exam="NEET-UG", rank=12000, category="General", college_type="Government")
        self.assertGreater(neet_res["summary"]["total"], 0)
        for row in neet_res["predictions"]:
            self.assertEqual(row["type"], "Government")

        with self.assertRaises(ValueError):
            predict_colleges(exam="KEAM", rank=0, category="General")

    def test_preference_list_endpoints_require_auth_and_persist(self):
        import backend.app as app_module

        user = self.db.register_user("prefuser@example.com", "pass123", "Ananya Pillai", "Parent")
        pred = predict_colleges(exam="KEAM", rank=4500, category="General")["predictions"][:2]

        with patch.object(app_module, "db", self.db):
            # Unauthenticated calls return 401
            with self.assertRaises(HTTPException) as ctx:
                app_module.get_college_preferences(x_user_token=None, authorization=None)
            self.assertEqual(ctx.exception.status_code, 401)

            with self.assertRaises(HTTPException) as ctx:
                app_module.save_college_preferences(
                    app_module.SavePreferencesRequest(preferences=pred),
                    x_user_token=None,
                    authorization=None,
                )
            self.assertEqual(ctx.exception.status_code, 401)

            # Save preferences for logged-in user (including duplicate check)
            save_res = app_module.save_college_preferences(
                app_module.SavePreferencesRequest(
                    preferences=pred + [pred[0]],
                    last_query={"exam": "KEAM", "rank": 4500, "category": "General"},
                ),
                x_user_token=user["token"],
                authorization=None,
            )
            self.assertEqual(len(save_res["preferences"]), 2)

            # Retrieve saved preferences
            get_res = app_module.get_college_preferences(x_user_token=user["token"], authorization=None)
            self.assertEqual(len(get_res["preferences"]), 2)
            self.assertEqual(get_res["preferences"][0]["id"], pred[0]["id"])
            self.assertEqual(get_res["last_query"]["rank"], 4500)


if __name__ == "__main__":
    unittest.main()
