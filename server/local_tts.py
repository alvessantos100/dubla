"""Offline Brazilian Portuguese synthesis via Kokoro v1 and eSpeak NG."""

import json
import threading
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

from .voice import DATA, Problem

ENGINE = DATA / "models" / "kokoro"
LIMIT = 430
guard = threading.Lock()


@lru_cache(maxsize=1)
def engine():
    import onnxruntime as ort
    from misaki.espeak import EspeakG2P

    options = ort.SessionOptions()
    options.intra_op_num_threads = 3
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    session = ort.InferenceSession(
        str(ENGINE / "onnx/model_quantized.onnx"),
        sess_options=options,
        providers=["CPUExecutionProvider"],
    )
    vocab = json.loads((ENGINE / "tokenizer.json").read_text())["model"]["vocab"]
    return EspeakG2P(language="pt-br"), vocab, session


@lru_cache(maxsize=3)
def styles(name):
    return np.fromfile(ENGINE / "voices" / (name + ".bin"), dtype=np.float32).reshape(-1, 1, 256)


def chunks(phonemes):
    while len(phonemes) > LIMIT:
        end = max(phonemes.rfind(c, LIMIT // 2, LIMIT) for c in ".?!;:,")
        if end < 0:
            end = phonemes.rfind(" ", 0, LIMIT)
        cut = end + 1 if end > 0 else LIMIT
        yield phonemes[:cut].strip()
        phonemes = phonemes[cut:].strip()
    if phonemes:
        yield phonemes


def make(dest: Path, name: str, text: str):
    with guard:
        if dest.exists():
            return dest
        g2p, vocab, model = engine()
        phonemes, _ = g2p(" ".join(text.split()))
        wav = []
        for piece in chunks(phonemes):
            tokens = [vocab[c] for c in piece if c in vocab and c != "$"]
            if not tokens:
                continue
            samples = model.run(
                None,
                {
                    "input_ids": np.array([[0, *tokens, 0]], np.int64),
                    "style": styles(name)[len(tokens) - 1],
                    "speed": np.array([1.0], np.float32),
                },
            )[0].reshape(-1)
            valid = np.nonzero(abs(samples) > 0.003)[0]
            if not valid.size:
                continue
            clip = samples[max(0, valid[0] - 700) : valid[-1] + 1450]
            wav.append(clip)
            wav.append(np.zeros(1100, np.float32))
        if not wav:
            raise Problem("Uma fala não contém palavras pronunciáveis. Revise a tradução.")
        audio = np.concatenate(wav)
        pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
        tmp = dest.with_suffix(".part")
        with wave.open(str(tmp), "wb") as w:
            w.setparams((1, 2, 24000, 0, "NONE", ""))
            w.writeframes(pcm.tobytes())
        tmp.replace(dest)
        return dest
