"""Offline recognition, translation and timed composition. One pipeline per machine."""

import json
import math
import os
import re
import subprocess
import wave
from functools import lru_cache

from . import voice
from .voice import DATA, Problem

os.environ.setdefault("HF_HOME", str(DATA / "hf"))
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("OMP_NUM_THREADS", "3")
MODELS = DATA / "models"
RATE = 24000
SAFE = ["-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,mp4,m4a,3gp,3g2,mj2"]


def execute(
    command, timeout=900, message="O FFmpeg não conseguiu ler este vídeo. Tente um MP4 com áudio."
):
    try:
        return subprocess.run(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        raise Problem(message) from None


def ff(*args, **kwargs):
    return execute(
        ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", "-threads", "3", *args],
        **kwargs,
    )


def inspect(folder):
    probe = execute(
        [
            "ffprobe",
            "-v",
            "error",
            *SAFE,
            "-show_entries",
            "format=duration:stream=codec_type,codec_name,width,height,duration",
            "-of",
            "json",
            folder / "source",
        ],
        timeout=35,
    )
    info = json.loads(probe)
    streams = info.get("streams", [])
    if not any(s["codec_type"] == "audio" for s in streams):
        raise Problem("Não encontramos uma faixa de áudio nesse vídeo.")
    vid = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not vid:
        raise Problem("O arquivo deve ter uma faixa de vídeo.")
    try:
        duration = float(vid.get("duration") or info["format"]["duration"])
    except (ValueError, KeyError):
        raise Problem("Não foi possível identificar a duração do vídeo.")
    if not 0.3 <= duration <= 7200:
        raise Problem("Envie um vídeo com duração de até 2 horas.")
    if vid.get("width", 0) * vid.get("height", 0) > 4096 * 2304:
        raise Problem("O vídeo excede a resolução 4K. Use uma versão menor.")
    return duration, vid.get("codec_name")


def split_words(segments, advance, duration):
    parts = []
    words = []

    def flush():
        if not words:
            return
        phrase = "".join(w.word for w in words).strip()
        start = max(parts[-1]["end"] if parts else 0, words[0].start)
        end = min(duration, max(start + 0.15, words[-1].end))
        if phrase and start < end:
            parts.append(dict(start=round(start, 3), end=round(end, 3), en=phrase))
        words.clear()

    for seg in segments:
        advance(min(1, seg.end / duration))
        for w in seg.words or []:
            if words and (
                w.start - words[-1].end > 0.85
                or w.end - words[0].start > 16
                or (w.end - words[0].start > 9 and re.search("[,;:]$", words[-1].word))
            ):
                flush()
            words.append(w)
            if re.search(r"""[.!?]["'”]*$""", w.word) and not re.search(
                r"\b(Mr|Dr|Mrs|Ms|Prof)\.$", w.word
            ):
                flush()
    flush()
    if not parts:
        raise Problem("Não detectamos fala. Confira o volume e o idioma do vídeo.")
    return parts


@lru_cache(maxsize=1)
def recognizer():
    from faster_whisper import WhisperModel

    return WhisperModel(
        str(MODELS / "whisper"),
        device="cpu",
        compute_type="int8",
        cpu_threads=3,
        local_files_only=True,
    )


@lru_cache(maxsize=1)
def translator():
    import ctranslate2
    from sentencepiece import SentencePieceProcessor

    return (
        ctranslate2.Translator(
            str(MODELS / "opus-int8"), device="cpu", compute_type="int8", intra_threads=3
        ),
        SentencePieceProcessor(model_file=str(MODELS / "opus/source.spm")),
        SentencePieceProcessor(model_file=str(MODELS / "opus/target.spm")),
    )


def prepare(folder, duration, update):
    wav = folder / "speech.wav"
    reuse = False
    if wav.is_file():
        try:
            with wave.open(str(wav), "rb") as audio:
                reuse = (
                    audio.getparams()[:3] == (1, 2, 16000)
                    and abs(audio.getnframes() / 16000 - duration) < 0.08
                    and wav.stat().st_size >= 2 * audio.getnframes()
                )
        except (EOFError, wave.Error, OSError):
            pass
    if not reuse:
        update("Extraindo áudio", 4)
        ff(
            *SAFE,
            "-i",
            folder / "source",
            "-map",
            "0:a:0",
            "-vn",
            "-af",
            "aresample=async=1:first_pts=0",
            "-t",
            str(duration),
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            wav,
        )
    try:
        update("Carregando o reconhecimento de voz", 9)
        segs, _ = recognizer().transcribe(
            str(wav),
            language="en",
            beam_size=4,
            word_timestamps=True,
            vad_filter=True,
            vad_parameters=dict(min_silence_duration_ms=630),
            condition_on_previous_text=False,
        )
        update("Transcrevendo inglês", 10)
        parts = split_words(
            segs, lambda f: update("Transcrevendo inglês", 10 + int(56 * f)), duration
        )
    finally:
        wav.unlink(missing_ok=True)
    update("Traduzindo para PT-BR", 67)
    tr, src, tgt = translator()
    for start in range(0, len(parts), 8):
        batch = parts[start : start + 8]
        encoded = [[">>pob<<", *src.encode(p["en"], out_type=str), "</s>"] for p in batch]
        results = tr.translate_batch(
            encoded, beam_size=4, max_decoding_length=240, no_repeat_ngram_size=5
        )
        for p, res in zip(batch, results):
            p["pt"] = tgt.decode(res.hypotheses[0]).strip()
        update("Traduzindo para PT-BR", 67 + int(31 * (start + len(batch)) / len(parts)))
    return parts


def timestamp(sec):
    s, ms = divmod(round(sec * 1000), 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def subtitles(parts):
    return (
        "\n\n".join(
            f"{n}\n{timestamp(p['start'])} --> {timestamp(p['end'])}\n{p['pt']}"
            for n, p in enumerate([p for p in parts if p["pt"]], 1)
        )
        + "\n"
    )


def fit(audio, frames):
    with wave.open(str(audio), "rb") as w:
        actual = w.getnframes()
        if actual <= frames:
            return w.readframes(actual)
    speed = actual / max(frames, 1) * 1.015
    steps = max(1, math.ceil(math.log2(speed)))
    chain = ",".join(["atempo=%.6f" % (speed ** (1 / steps))] * steps)
    # Pad the tail before time-stretching so the last phoneme isn't dropped.
    data = ff("-i", audio, "-af", "apad=pad_dur=0.08," + chain, "-f", "s16le", "pipe:1")
    return data[: frames * 2]


def render(folder, job, update):
    parts = [p for p in job["parts"] if p["pt"]]
    duration = job["duration"]
    total = round(duration * RATE)
    target = folder / "timeline.wav"
    with wave.open(str(target), "wb") as output:
        output.setparams((1, 2, RATE, 0, "NONE", ""))

        def pad(until):
            while output.tell() < until:
                output.writeframesraw(bytes(min(RATE, until - output.tell()) * 2))

        for i, p in enumerate(parts):
            update(f"Gerando voz · {i + 1} de {len(parts)}", 4 + int(77 * i / len(parts)))
            clip = voice.synthesize(folder, job["voice"], p["pt"])
            start = round(p["start"] * RATE)
            end = round((parts[i + 1]["start"] if i + 1 < len(parts) else duration) * RATE)
            pad(start)
            output.writeframesraw(fit(clip, max(1, end - start)))
        pad(total)
    update("Finalizando áudio", 83)
    ff("-i", target, "-c:a", "libmp3lame", "-b:a", "160k", folder / "dub.mp3")
    if job["format"] == "mp4":
        update("Montando vídeo", 87)
        enc = (
            ["-c:v", "copy"]
            if job["codec"] == "h264"
            else [
                "-c:v",
                "libx264",
                "-preset",
                "veryfast",
                "-crf",
                "20",
                "-pix_fmt",
                "yuv420p",
                "-vf",
                "pad=ceil(iw/2)*2:ceil(ih/2)*2",
                "-threads",
                "3",
            ]
        )
        ff(
            *SAFE,
            "-i",
            folder / "source",
            "-i",
            target,
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            *enc,
            "-t",
            str(duration),
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-metadata:s:a:0",
            "language=por",
            "-movflags",
            "+faststart",
            folder / "dub.mp4",
            timeout=14400,
            message="Falha ao exportar o vídeo. Tente exportar só o áudio em MP3.",
        )
    update("Concluindo", 99)
    target.unlink(missing_ok=True)
