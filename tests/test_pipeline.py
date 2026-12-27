import io
import json
import os
import shutil
import tempfile
import time
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from server import app, media, voice

# Resolve model paths before redirecting the usage database to the temporary folder.
from server import local_tts as local_tts


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.folder = Path(self.tmp.name)
        for module, key, val in [
            (app, "jobs", self.folder),
            (voice, "DATA", self.folder),
            (app, "DATA", self.folder),
        ]:
            switch = patch.object(module, key, val)
            switch.start()
            self.addCleanup(switch.stop)
        self.c = TestClient(
            app.app, base_url="http://127.0.0.1:8731", headers={"x-dubla": "studio"}
        )
        self.addCleanup(self.c.close)

    def test_whisper_audio_decoder(self):
        from faster_whisper.audio import decode_audio

        path = self.folder / "sample.wav"
        with wave.open(str(path), "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", ""))
            wav.writeframes(bytes(2 * 16000))
        samples = decode_audio(str(path), sampling_rate=16000)
        self.assertEqual(len(samples), 16000)

    def test_limits(self):
        self.assertEqual(voice.usage("Chirp 3 HD", external=899998)["remaining"], 2)
        voice.usage("Chirp 3 HD", 2)
        with self.assertRaises(voice.Problem):
            voice.usage("Chirp 3 HD", 1)
        self.assertEqual(voice.usage("WaveNet")["remaining"], 3600000)
        self.assertEqual(voice.usage("Chirp 3 HD")["remaining"], 0)
        with patch.object(voice, "month", return_value="2099-10"):
            self.assertEqual(voice.usage("Chirp 3 HD")["remaining"], 900000)

    def test_cache_and_failure(self):
        import base64

        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setparams((1, 2, 24000, 0, "NONE", ""))
            w.writeframes(bytes(4800))
        name = "pt-BR-Chirp3-HD-Aoede"
        with (
            patch.object(voice, "credential", return_value="demo"),
            patch.object(
                voice, "google", return_value={"audioContent": base64.b64encode(buf.getvalue())}
            ) as call,
        ):
            voice.synthesize(self.folder, name, "Olá!")
            voice.synthesize(self.folder, name, "Olá!")
            self.assertEqual(call.call_count, 1)
            self.assertEqual(voice.usage("Chirp 3 HD")["used"], 4)
            call.side_effect = voice.Problem("Sem rede")
            with self.assertRaises(voice.Problem):
                voice.synthesize(self.folder, name, "abc")
            self.assertEqual(voice.usage("Chirp 3 HD")["used"], 7)
            self.assertEqual(voice.cost(self.folder, name, ["Olá!", "abc", "abc"]), 3)

    def test_guards(self):
        self.assertEqual(
            self.c.get("/api/status", headers={"host": "external.example"}).status_code, 403
        )
        self.assertEqual(
            self.c.post("/api/google", headers={"origin": "https://external.example"}).status_code,
            403,
        )
        self.assertEqual(self.c.get("/api/jobs/invalid").status_code, 404)
        self.assertEqual(
            self.c.post(
                "/api/jobs?name=no.txt&voice_id=pf_dora&output=mp4", content=b"test"
            ).status_code,
            400,
        )
        self.assertEqual(self.c.get("/api/preview/unknown").status_code, 404)
        with patch.object(voice, "credential", return_value=""):
            with self.assertRaises(voice.Problem):
                voice.check_budget(self.folder, "pt-BR-Wavenet-A", ["Fala."])
            self.assertEqual(voice.check_budget(self.folder, "pf_dora", ["Fala."]), 0)

    def poll(self, path):
        start = time.monotonic()
        while time.monotonic() - start < 240:
            j = self.c.get(path).json()
            if j["status"] not in app.busy:
                return j
            time.sleep(0.25)
        self.fail("Timeout")

    @unittest.skipUnless(
        os.getenv("DUBLA_TEST_VIDEO"), "Provide a short English clip to run offline test"
    )
    @patch("server.voice.google", side_effect=AssertionError("Unexpected Google request"))
    @patch("socket.create_connection", side_effect=AssertionError("Unexpected network request"))
    def test_offline(self, network, google):
        file = Path(os.environ["DUBLA_TEST_VIDEO"])
        j = self.c.post(
            "/api/jobs?name=teste.mp4&voice_id=pf_dora&output=mp4", content=file.read_bytes()
        ).json()
        path = "/api/jobs/" + j["id"]
        j = self.poll(path)
        self.assertEqual(j["status"], "review", j)
        print("Transcrição e tradução:", j["parts"], flush=True)
        self.assertGreater(len(j["parts"]), 1)
        lines = [p["pt"] for p in j["parts"]]
        self.assertIn("vídeo", " ".join(lines))
        text = self.c.get(path + "/file/srt").text
        self.assertIn("-->", text)
        self.assertIn("vídeo", text)
        for fmt in ("mp4", "mp3"):
            if fmt == "mp3":
                job = app.read(j["id"])
                job.update(status="review")
                app.save(job)
            payload = dict(lines=lines, voice="pf_dora", format=fmt)
            self.assertEqual(self.c.post(path + "/save", json=payload).status_code, 200)
            self.assertEqual(self.c.post(path + "/generate", json=payload).status_code, 200)
            out = self.poll(path)
            self.assertEqual(out["status"], "done", out)
            self.assertEqual(self.c.get(path + "/file/audio").status_code, 200)
            data = self.c.get(path + "/file/result").content
            outpath = self.folder / ("teste." + fmt)
            outpath.write_bytes(data)
            streams = json.loads(
                media.execute(
                    [
                        "ffprobe",
                        "-v",
                        "error",
                        "-show_entries",
                        "stream=codec_name,duration",
                        "-of",
                        "json",
                        outpath,
                    ]
                )
            )["streams"]
            print(fmt, streams, flush=True)
            self.assertIn("aac" if fmt == "mp4" else "mp3", [s["codec_name"] for s in streams])
            self.assertLess(abs(float(streams[-1]["duration"]) - j["duration"]), 0.2)
            if os.getenv("DUBLA_SAMPLE"):
                dest = Path(os.environ["DUBLA_SAMPLE"])
                shutil.copy(outpath, dest / ("teste." + fmt))
                (dest / "teste.srt").write_text(text)
        self.assertEqual(self.c.delete(path).status_code, 200)
        google.assert_not_called()
        network.assert_not_called()
        self.assertTrue(
            all(not q["used"] for q in self.c.get("/api/status").json()["quotas"].values())
        )
