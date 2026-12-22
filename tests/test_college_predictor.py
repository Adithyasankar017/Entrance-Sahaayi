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

    def test_college_rankings_endpoint(self):
        import backend.app as app_module

        eng_res = app_module.get_college_rankings(category="engineering")
        self.assertEqual(len(eng_res["categories"]), 5)
        self.assertEqual(eng_res["active_category"]["id"], "engineering")
        self.assertEqual(eng_res["total"], 10)
        self.assertIn("IIT Madras".lower().replace("iit", "indian institute of technology"), eng_res["colleges"][0]["name"].lower())
        self.assertIn("google.com/search", eng_res["colleges"][0]["review_search_url"])

        # Filter search works (e.g., Kerala in MBA returns IIM Kozhikode)
        mba_kerala = app_module.get_college_rankings(category="mba", search="Kerala")
        self.assertEqual(mba_kerala["total"], 1)
        self.assertIn("Kozhikode", mba_kerala["colleges"][0]["name"])

        # Invalid category returns 404
        with self.assertRaises(HTTPException) as ctx:
            app_module.get_college_rankings(category="nonexistent")
        self.assertEqual(ctx.exception.status_code, 404)

    def test_all_reference_predictor_exams_and_domicile_gender(self):
        meta = get_predictor_metadata()
        for exam_name in ["KEAM", "JEE Main", "GATE", "NEET-UG", "NEET PG", "MHT CET", "TS EAMCET", "AP EAMCET", "CLAT"]:
            self.assertIn(exam_name, meta["exams"])

        # GATE includes PSU options
        gate_res = predict_colleges(exam="GATE", rank=450, category="General")
        self.assertTrue(any("PSU" in p["type"] for p in gate_res["predictions"]))
        self.assertIn("PSU", gate_res["counselling_tip"])

        # CLAT, NEET PG, MHT CET, TS EAMCET, AP EAMCET all return matches
        self.assertGreater(predict_colleges(exam="CLAT", rank=300, category="General")["summary"]["total"], 0)
        self.assertGreater(predict_colleges(exam="NEET PG", rank=2000, category="General")["summary"]["total"], 0)
        self.assertGreater(predict_colleges(exam="MHT CET", rank=1500, category="General")["summary"]["total"], 0)
        self.assertGreater(predict_colleges(exam="TS EAMCET", rank=2500, category="General")["summary"]["total"], 0)
        self.assertGreater(predict_colleges(exam="AP EAMCET", rank=3000, category="General")["summary"]["total"], 0)

        # Female-Only relaxation widens indicative closing rank for JEE Main central institutes
        gn = predict_colleges(exam="JEE Main", rank=5500, category="General", gender="Gender-Neutral")
        fo = predict_colleges(exam="JEE Main", rank=5500, category="General", gender="Female-Only")
        gn_nitc = next(p for p in gn["predictions"] if p["id"] == "jee_nitc_cs")
        fo_nitc = next(p for p in fo["predictions"] if p["id"] == "jee_nitc_cs")
        self.assertGreater(fo_nitc["closing_rank"], gn_nitc["closing_rank"])
        self.assertIn("Female-Only", fo_nitc["adjustment_note"])

        # Domicile filter returns only Home State / State Merit quotas
        hs_res = predict_colleges(exam="JEE Main", rank=5000, category="General", domicile="Home State")
        self.assertGreater(hs_res["summary"]["total"], 0)
        for p in hs_res["predictions"]:
            self.assertIn("home", p["quota"].lower())

    def test_rank_predictor_all_exams_and_validation(self):
        from rank_predictor import get_rank_predictor_metadata, predict_rank

        meta = get_rank_predictor_metadata()
        exam_ids = [e["id"] for e in meta["exams"]]
        for expected in ["JEE Main", "GATE", "NEET-UG", "NEET PG", "KEAM"]:
            self.assertIn(expected, exam_ids)

        # JEE Main difficulty shift: tough paper gives better (lower) rank than easy paper for same raw score
        easy_jee = predict_rank(exam="JEE Main", score=160, difficulty="easy")
        tough_jee = predict_rank(exam="JEE Main", score=160, difficulty="tough")
        self.assertLess(tough_jee["estimated_rank_mid"], easy_jee["estimated_rank_mid"])
        self.assertGreater(tough_jee["estimated_percentile"], easy_jee["estimated_percentile"])

        # GATE returns normalized score out of 1000 and rank band
        gate_res = predict_rank(exam="GATE", score=65, difficulty="moderate")
        self.assertIsNotNone(gate_res["estimated_gate_score"])
        self.assertTrue(700 <= gate_res["estimated_gate_score"] <= 820)
        self.assertLessEqual(gate_res["estimated_rank_low"], gate_res["estimated_rank_mid"])
        self.assertLessEqual(gate_res["estimated_rank_mid"], gate_res["estimated_rank_high"])

        # NEET-UG, NEET PG, KEAM return valid rank predictions that flow into predict_colleges()
        neet_res = predict_rank(exam="NEET-UG", score=640)
        self.assertGreater(predict_colleges(exam=neet_res["college_predictor_exam"], rank=neet_res["estimated_rank_mid"])["summary"]["total"], 0)

        neetpg_res = predict_rank(exam="NEET PG", score=600)
        self.assertGreater(predict_colleges(exam=neetpg_res["college_predictor_exam"], rank=neetpg_res["estimated_rank_mid"])["summary"]["total"], 0)

        keam_res = predict_rank(exam="KEAM", score=210, board_pcm_pct=92)
        self.assertAlmostEqual(keam_res["composite_score"], 210 + (92 * 3), places=1)
        self.assertGreater(predict_colleges(exam=keam_res["college_predictor_exam"], rank=keam_res["estimated_rank_mid"])["summary"]["total"], 0)

        # Out-of-range scores raise ValueError
        with self.assertRaises(ValueError):
            predict_rank(exam="JEE Main", score=350)
        with self.assertRaises(ValueError):
            predict_rank(exam="GATE", score=120)
        with self.assertRaises(ValueError):
            predict_rank(exam="NEET-UG", score=750)

    def test_unified_college_catalog_and_compare_endpoint(self):
        import backend.app as app_module

        catalog_res = app_module.get_colleges_catalog()
        self.assertGreater(catalog_res["total"], 40)
        first = catalog_res["colleges"][0]
        self.assertIn("web_reviews", first["review_links"])
        self.assertIn("placements", first["review_links"])
        self.assertIn("student_forum", first["review_links"])

        # Search filtering works
        kerala_res = app_module.get_colleges_catalog(search="Kerala")
        self.assertGreater(kerala_res["total"], 5)

        # Comparing fewer than 2 colleges returns 400
        with self.assertRaises(HTTPException) as ctx:
            app_module.compare_colleges_endpoint(app_module.CompareCollegesRequest(college_ids=[first["id"]]))
        self.assertEqual(ctx.exception.status_code, 400)

        # Comparing 2-3 colleges returns merged comparison details
        ids = [c["id"] for c in catalog_res["colleges"][:3]]
        cmp_res = app_module.compare_colleges_endpoint(app_module.CompareCollegesRequest(college_ids=ids))
        self.assertEqual(len(cmp_res["colleges"]), 3)

    def test_courses_list_endpoint(self):
        import backend.app as app_module

        all_res = app_module.get_courses_list()
        self.assertGreaterEqual(all_res["total"], 18)
        self.assertGreater(len(all_res["interests"]), 5)

        # Alphabetical sorting works
        alpha_res = app_module.get_courses_list(sort="alphabetical")
        names = [c["name"].lower() for c in alpha_res["courses"]]
        self.assertEqual(names, sorted(names))

        # Filtering by interest and search works
        law_res = app_module.get_courses_list(interest="Law")
        self.assertEqual(law_res["total"], 1)
        self.assertIn("LL.B", law_res["courses"][0]["name"])

        robo_res = app_module.get_courses_list(search="Robotics")
        self.assertEqual(robo_res["total"], 1)
        self.assertIn("Robotics", robo_res["courses"][0]["name"])


if __name__ == "__main__":
    unittest.main()
