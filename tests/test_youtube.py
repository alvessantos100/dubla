import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from threading import Event
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app
from server import youtube as yt
from server.voice import Problem


class ImportTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.root = self.folder / "downloads"
        self.root.mkdir()
        self.jobs = self.folder / "jobs"
        self.jobs.mkdir()
        for obj, key, val in [(yt, "directory", self.root), (app, "jobs", self.jobs)]:
            setter = patch.object(obj, key, val)
            setter.start()
            self.addCleanup(setter.stop)
        self.c = TestClient(
            app.app, base_url="http://127.0.0.1:8731", headers={"x-dubla": "studio"}
        )
        self.addCleanup(self.c.close)

    def test_links(self):
        key = "abc_def-123"
        for url in [
            f"http://www.youtube.com/watch?v={key}&list=PL123&t=3s",
            f"https://youtu.be/{key}?si=z",
            f"youtube.com/shorts/{key}",
            f"https://m.youtube.com/watch?v={key}",
            f"www.youtube-nocookie.com/embed/{key}",
        ]:
            self.assertEqual(yt.video_id(url), key)
        for url in [
            "http://localhost",
            "youtube.com/playlist?list=foo",
            "youtube.com.evil.example/watch?v=" + key,
            "https://youtube.com@evil.example/" + key,
            "file:///tmp/test",
            "youtube.com/watch?v=tooShort",
            "https://youtu.be/" + key + "/../../other",
            "https://127.0.0.1:8731/watch?v=" + key,
        ]:
            self.assertEqual(self.c.post("/api/youtube", json={"url": url}).status_code, 400)
        self.assertEqual(
            self.c.post("/api/youtube", json={"url": "youtu.be/" + key, "quality": 99}).status_code,
            400,
        )
        self.assertEqual(self.c.get("/api/youtube/nope/mp4").status_code, 404)
        self.assertEqual(self.c.get("/api/youtube").json(), [])

    def test_constraints(self):
        for info in [
            {"duration": 7300},
            {"is_live": True},
            {"availability": "private"},
            {"filesize": yt.LIMIT + 5},
            {"has_drm": True},
            {"age_limit": 18},
        ]:
            with self.assertRaises(Problem):
                yt.public_video(info)
        self.assertEqual(yt.video_title("../exemplo: *?"), "exemplo")
        self.assertIn("login", yt.friendly(Exception("Sign in to confirm")))

    def wait_item(self):
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            item = self.c.get("/api/youtube").json()[0]
            if item["state"] not in ("running", "queued"):
                return item
            time.sleep(0.05)
        self.fail("Download timeout")

    def test_cancel(self):
        entered = Event()

        def fake(folder, it, update, stop):
            (folder / "media.part").write_bytes(b"partial")
            entered.set()
            stop.wait(5)
            update(percent=20)

        with patch.object(yt, "fetch", side_effect=fake):
            payload = {"url": "youtu.be/abc_def-123"}
            uid = self.c.post("/api/youtube", json=payload).json()["id"]
            self.assertTrue(entered.wait(3))
            self.assertEqual(self.c.post("/api/youtube", json=payload).json()["id"], uid)
            self.assertEqual(self.c.post("/api/youtube/" + uid + "/cancel").status_code, 200)
            self.assertEqual(self.wait_item()["state"], "cancelled")
            self.assertFalse((self.root / uid / "media.part").exists())

    def test_file_and_studio(self):
        def fake(folder, it, update, stop):
            subprocess.run(
                [
                    "ffmpeg",
                    "-loglevel",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    "color=black:size=240x160",
                    "-f",
                    "lavfi",
                    "-i",
                    "anullsrc",
                    "-t",
                    "1",
                    "-c:v",
                    "libx264",
                    "-c:a",
                    "aac",
                    "-f",
                    "mp4",
                    folder / "source",
                ],
                check=True,
            )
            return {"title": "Um vídeo!", "height": 160}

        with patch.object(yt, "fetch", side_effect=fake):
            obj = self.c.post(
                "/api/youtube", json={"url": "youtu.be/abc_def-123", "quality": 720}
            ).json()
            self.assertEqual(self.wait_item()["state"], "ready")
        path = "/api/youtube/" + obj["id"]
        file = self.c.get(path + "/mp4")
        self.assertEqual(file.headers["content-type"], "video/mp4")
        self.assertTrue(file.headers["content-disposition"].startswith("attachment"))
        self.assertEqual(
            self.c.get(path + "/mp4?inline=true", headers={"Range": "bytes=0-20"}).status_code, 206
        )
        with (
            patch.object(app, "status", return_value={"models": True}),
            patch.object(
                app.media, "prepare", return_value=[dict(en="Hi", pt="Oi", start=0, end=1)]
            ),
        ):
            j = self.c.post(path + "/dub").json()
            self.assertEqual(self.c.delete(path).status_code, 200)
            self.assertEqual((self.jobs / j["id"] / "source").read_bytes(), file.content)
            for _ in range(80):
                if not app.live:
                    break
                time.sleep(0.05)
            self.assertEqual(app.read(j["id"])["status"], "review")
            self.assertEqual(self.c.get("/api/youtube").json(), [])
