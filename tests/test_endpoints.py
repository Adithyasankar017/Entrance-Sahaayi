import io
import asyncio
import unittest
from fastapi import HTTPException, UploadFile
from backend.app import get_exam_news, create_exam_news, delete_exam_news, NewsRequest, upload_marksheet

class TestDirectEndpoints(unittest.TestCase):
    def test_news_endpoint_flow(self):
        # 1. Fetch news
        res = get_exam_news()
        self.assertIn("news", res)
        self.assertIn("sync_meta", res)
        self.assertGreater(res["total"], 0)

        # 2. Filter by exam
        res_keam = get_exam_news(exam="KEAM")
        self.assertTrue(all(n.get("exam", "").lower() in ["keam", "all"] for n in res_keam["news"]))

        # 3. Create manual announcement
        req = NewsRequest(
            title="Direct Test Circular",
            exam="KEAM",
            category="Registration",
            date="Nov 13, 2026",
            summary="Unit test manual broadcast",
            urgent=True
        )
        create_res = create_exam_news(req, x_admin_key="admin123")
        created_id = create_res["news"]["id"]
        self.assertEqual(create_res["news"]["source"], "admin_manual")
        self.assertFalse(create_res["news"]["auto_synced"])

        # 4. Delete manual announcement
        del_res = delete_exam_news(created_id, x_admin_key="admin123")
        self.assertIn("removed", del_res["message"].lower())

    def test_upload_marksheet_image_endpoint(self):
        from PIL import Image, ImageDraw, ImageFont

        try:
            font = ImageFont.truetype("arial.ttf", 34)
        except Exception:
            font = ImageFont.load_default()

        img = Image.new("RGB", (1200, 500), "white")
        draw = ImageDraw.Draw(img)
        draw.text((40, 40), "Physics: 90\nChemistry: 85\nMathematics: 95\nTotal: 90%", fill="black", font=font)

        for ext, fmt in [("jpg", "JPEG"), ("jpeg", "JPEG"), ("png", "PNG")]:
            buf = io.BytesIO()
            img.save(buf, format=fmt)
            buf.seek(0)
            up = UploadFile(filename=f"sample.{ext}", file=buf)
            res = asyncio.run(upload_marksheet(file=up, interests="Engineering", budget="Govt / Merit"))
            self.assertEqual(res["detected_stream"], "PCM")
            self.assertAlmostEqual(res["detected_percentage"], 90.0, delta=1.0)

        # Unsupported extension returns 400
        bad_up = UploadFile(filename="virus.exe", file=io.BytesIO(b"nope"))
        with self.assertRaises(HTTPException) as ctx:
            asyncio.run(upload_marksheet(file=bad_up, interests="", budget="Govt / Merit"))
        self.assertEqual(ctx.exception.status_code, 400)

if __name__ == "__main__":
    unittest.main()

