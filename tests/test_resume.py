"""Check restart handling in an isolated directory, independent from the live server."""

import tempfile
import unittest
import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from server import app, media


class ResumeTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.overrides = patch.multiple(app, jobs=self.root, live=set(), stop=set())
        self.overrides.start()
        self.addCleanup(self.overrides.stop)

    def create(self, idx, state="preparing", **options):
        uid = str(idx).zfill(32)
        folder = self.root / uid
        folder.mkdir()
        (folder / "source").write_bytes(b"original")
        record = {
            "id": uid,
            "status": state,
            "parts": [],
            "voice": "pf_dora",
            "progress": 4,
            **options,
        }
        app.save(record)
        return uid

    def test_pending_only_once(self):
        old = self.create(1)
        queued = self.create(2, "queued", mode="rendering", parts=[{"pt": "Olá."}])
        done = self.create(3, "done")
        failed = self.create(4, "error")
        review = self.create(5, "review")
        with patch.object(app.pool, "submit") as submit:
            app.restore_pending()
            app.restore_pending()
            self.assertEqual(submit.call_count, 2)
            self.assertEqual(app.read(queued)["mode"], "rendering")
            self.assertEqual(app.read(old)["mode"], "preparing")
        self.assertEqual(app.read(done)["status"], "done")
        self.assertEqual(app.read(failed)["status"], "error")
        self.assertEqual(app.read(review)["status"], "review")

    def test_unavailable_input_and_paid_voices(self):
        missing = self.create(6)
        (self.root / missing / "source").unlink()
        cloud = self.create(7, "rendering", voice="pt-BR-Chirp3-HD-Aoede", parts=[{"pt": "Olá."}])
        with patch.object(app.pool, "submit") as submit:
            app.restore_pending()
            submit.assert_not_called()
        self.assertEqual(app.read(missing)["status"], "error")
        self.assertEqual(app.read(cloud)["status"], "review")
        self.assertEqual(app.read(cloud)["parts"][0]["pt"], "Olá.")

    def test_complete_audio_is_reused(self):
        wav = self.root / "speech.wav"
        with wave.open(str(wav), "wb") as w:
            w.setparams((1, 2, 16000, 0, "NONE", ""))
            w.writeframes(bytes(32000))
        seg = SimpleNamespace(end=1.0, words=[SimpleNamespace(word="Video.", start=0.0, end=1.0)])
        with (
            patch.object(media, "ff") as ff,
            patch.object(media, "recognizer") as rec,
            patch.object(media, "translator") as tr,
        ):
            rec.return_value.transcribe.return_value = ([seg], None)
            tr.return_value = (
                SimpleNamespace(
                    translate_batch=lambda *args, **kwargs: [
                        SimpleNamespace(hypotheses=[["Video"]])
                    ]
                ),
                SimpleNamespace(encode=lambda *args, **kwargs: ["Video"]),
                SimpleNamespace(decode=lambda _: "Vídeo."),
            )
            result = media.prepare(self.root, 1.0, lambda *a: None)
            ff.assert_not_called()
            self.assertEqual(result[0]["pt"], "Vídeo.")
