import os
import sys
import unittest

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'backend')))

from pdf_parser import DocumentParser
from rag_engine import RAGSystem

class TestEntranceSahaayiV2(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.data_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'data'))
        cls.rag = RAGSystem(data_dir=cls.data_dir)

    def test_faqs_loaded(self):
        self.assertGreater(len(self.rag.faqs), 0, "FAQs should be loaded from data/faqs.json")

    def test_faq_short_circuit_query(self):
        res = self.rag.query("What is the minimum eligibility criteria for JEE Main?", persona="Student")
        self.assertTrue(res["is_faq_short_circuit"], "Query should trigger FAQ short-circuit")

    def test_strict_grounding_notice_for_unrelated_query(self):
        res = self.rag.query("What is the recipe for chocolate cake?", persona="Student")
        self.assertIn("Strict Grounding Notice", res["answer"], "Unrelated query should trigger strict grounding warning notice")
        self.assertEqual(len(res["sources"]), 0)

    def test_exam_context_filtered_query(self):
        res = self.rag.query("How is rank calculated?", persona="Parent", exam_context="KEAM")
        self.assertIn("KEAM", res["answer"])
        self.assertIn("Parent Guidance Briefing [KEAM]", res["answer"])

    def test_student_profile_analyzer(self):
        analysis = self.rag.analyze_student_profile(
            stream="PCM",
            class12_marks=86.5,
            physics=88.0,
            math=90.0,
            bio=0.0,
            interests=["Artificial Intelligence", "Software Engineering"],
            budget="Govt / Merit"
        )
        self.assertIn("student_summary", analysis)
        self.assertGreater(len(analysis["recommendations"]), 0)
        jee_rec = next(r for r in analysis["recommendations"] if "JEE" in r["exam"])
        self.assertIn("Eligible", jee_rec["eligibility_verdict"])

    def test_parse_and_analyze_marksheet(self):
        doc_path = os.path.join(self.data_dir, "documents", "JEE_Main_Information_Brochure.txt")
        if os.path.exists(doc_path):
            result = self.rag.parse_and_analyze_marksheet(doc_path, interests=["AI", "Engineering"])
            self.assertIn("recommendations", result)
            self.assertIn("detected_percentage", result)

    def test_conversational_greeting_with_exam_context(self):
        res = self.rag.query("hello", persona="Student", exam_context="NEET-UG")
        self.assertEqual(len(res["sources"]), 0, "Greetings should not retrieve brochure citations")
        self.assertIn("NEET-UG", res["answer"])
        self.assertIn("How can I help you", res["answer"])

    def test_conversational_identity_query(self):
        res = self.rag.query("who are you", persona="Student")
        self.assertEqual(len(res["sources"]), 0)
        self.assertIn("Sree", res["answer"])

    def test_hey_sree_wake_word_query(self):
        res = self.rag.query("Hey Sree", persona="Student")
        self.assertEqual(len(res["sources"]), 0)
        self.assertIn("Sree", res["answer"])

    def test_malayalam_regional_query(self):
        res = self.rag.query("നീറ്റ് എന്നാ നടക്കുന്നേ", persona="Student", language="ml-IN")
        self.assertEqual(res["language"], "ml-IN")
        self.assertIn("പരീക്ഷാ തീയതി", res["answer"])
        self.assertNotIn("SECTION", res["answer"])
        self.assertNotIn("guidelines, there is NO upper age limit", res["answer"])

    def test_malayalam_keam_formula_query(self):
        res = self.rag.query("കീം റാങ്ക് ഫോർമുല", persona="Student", language="ml-IN")
        self.assertEqual(res["language"], "ml-IN")
        self.assertIn("50:50", res["answer"])
        self.assertIn("റാങ്ക്", res["answer"])

    def test_parse_and_analyze_marksheet_images(self):
        import tempfile
        from PIL import Image, ImageDraw, ImageFont

        try:
            font = ImageFont.truetype("arial.ttf", 36)
        except Exception:
            font = ImageFont.load_default()

        # 1. PNG PCM marksheet with subject scores and percentage
        img_pcm = Image.new("RGB", (1400, 600), "white")
        draw = ImageDraw.Draw(img_pcm)
        draw.text(
            (40, 40),
            "CLASS 12 BOARD MARKSHEET\nPhysics: 91\nChemistry: 89\nMathematics: 94\nOverall Percentage: 91.3%",
            fill="black",
            font=font,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            png_path = os.path.join(tmpdir, "marksheet_pcm.png")
            img_pcm.save(png_path, format="PNG")
            res_png = self.rag.parse_and_analyze_marksheet(png_path, interests=["AI"])
            self.assertEqual(res_png["detected_stream"], "PCM")
            self.assertAlmostEqual(res_png["detected_percentage"], 91.3, delta=0.5)
            self.assertTrue(any("JEE" in r["exam"] for r in res_png["recommendations"]))

            # 2. JPG/JPEG PCB marksheet without '%' sign (computed from subject marks)
            img_pcb = Image.new("RGB", (1400, 600), "white")
            draw_pcb = ImageDraw.Draw(img_pcb)
            draw_pcb.text(
                (40, 40),
                "HIGHER SECONDARY CERTIFICATE\nPhysics: 84\nChemistry: 82\nBiology: 92",
                fill="black",
                font=font,
            )
            jpg_path = os.path.join(tmpdir, "marksheet_pcb.jpg")
            img_pcb.save(jpg_path, format="JPEG")
            res_jpg = self.rag.parse_and_analyze_marksheet(jpg_path, interests=["Medicine"])
            self.assertEqual(res_jpg["detected_stream"], "PCB")
            self.assertAlmostEqual(res_jpg["detected_percentage"], 86.0, delta=1.0)
            self.assertTrue(any("NEET" in r["exam"] for r in res_jpg["recommendations"]))

            jpeg_path = os.path.join(tmpdir, "marksheet_pcb.jpeg")
            img_pcb.save(jpeg_path, format="JPEG")
            res_jpeg = self.rag.parse_and_analyze_marksheet(jpeg_path)
            self.assertEqual(res_jpeg["detected_stream"], "PCB")

            # 3. Blank image raises ValueError cleanly
            blank_path = os.path.join(tmpdir, "blank.png")
            Image.new("RGB", (400, 200), "white").save(blank_path, format="PNG")
            with self.assertRaises(ValueError):
                self.rag.parse_and_analyze_marksheet(blank_path)

if __name__ == "__main__":
    unittest.main()
