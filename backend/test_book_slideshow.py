"""Provider-free regressions for the Book Creator slideshow timing helpers."""
from pathlib import Path
import shutil
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import AsyncMock, patch
import subprocess
import tempfile
import unittest

from book_slideshow import estimate_page_duration, narration_mux_args


class SlideshowTimingTests(unittest.TestCase):
    def test_reading_time_scales_with_text_and_respects_compositor_limits(self):
        self.assertEqual(estimate_page_duration(None), 4)
        self.assertEqual(estimate_page_duration("  "), 4)
        self.assertEqual(estimate_page_duration("word " * 12), 7.25)
        self.assertEqual(estimate_page_duration("word " * 30), 16.25)
        self.assertEqual(estimate_page_duration("word " * 100), 20)

    def test_book_handoff_keeps_page_order_and_supplies_the_estimated_lengths(self):
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        import importlib.util

        fake_server = ModuleType("server")
        fake_server.app = FastAPI()

        async def current_user():
            return {"id": "test-user"}

        fake_server.get_user = current_user
        fake_server.db = SimpleNamespace(projects=SimpleNamespace(insert_one=AsyncMock()))
        bundle = {"book_id": "book-1", "title": "Original Book", "pages": [
            {"page": 1, "text": "Short page.", "image_url": "https://example.invalid/one.png"},
            {"page": 2, "text": "story " * 20, "image_url": "https://example.invalid/two.png"},
        ]}
        response = SimpleNamespace(status_code=200, json=lambda: bundle)
        upstream = AsyncMock()
        upstream.__aenter__.return_value.get.return_value = response
        spec = importlib.util.spec_from_file_location("test_slideshow_app", Path(__file__).with_name("app_v2.py"))
        module = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {"server": fake_server, spec.name: module}):
            spec.loader.exec_module(module)
            module.httpx = SimpleNamespace(AsyncClient=lambda **kw: upstream)
            result = TestClient(module.app).post("/api/v2/import/book-handoff", json={"token": "test-token-12345678901234"})
        self.assertEqual(result.status_code, 200, result.text)
        scenes = result.json()["project"]["scenes"]
        self.assertEqual([scene["page"] for scene in scenes], [1, 2])
        self.assertEqual([scene["duration"] for scene in scenes], [4, 11.25])
        self.assertEqual([scene["image_url"] for scene in scenes],
                         [page["image_url"] for page in bundle["pages"]])
        fake_server.db.projects.insert_one.assert_awaited_once()

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg CLI required")
    def test_short_narration_does_not_drop_later_frames(self):
        ffmpeg = shutil.which("ffmpeg")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            video, voice, output = (root / name for name in ("silent.mp4", "voice.wav", "final.mp4"))
            subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i",
                            "color=c=blue:s=64x64:r=24:d=3", "-c:v", "libx264", str(video)],
                           check=True, timeout=15)
            subprocess.run([ffmpeg, "-v", "error", "-f", "lavfi", "-i",
                            "sine=frequency=440:duration=0.5", str(voice)],
                           check=True, timeout=15)
            subprocess.run(narration_mux_args(ffmpeg, video, voice, output), check=True, timeout=15,
                           capture_output=True)
            for selector in ["v:0", "a:0"]:
                length = subprocess.run([
                    "ffprobe", "-v", "error", "-select_streams", selector, "-show_entries",
                    "stream=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(output),
                ], check=True, capture_output=True, text=True, timeout=15)
                self.assertAlmostEqual(float(length.stdout.strip()), 3, delta=0.12)


if __name__ == "__main__":
    unittest.main()
