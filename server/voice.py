"""Google Cloud Text-to-Speech client. Only the translated text goes to Google."""

import base64
import datetime as dt
import hashlib
import io
import os
import sqlite3
import threading
import time
import wave
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.getenv("DUBLA_DATA", ROOT / "data")).resolve()
DATA.mkdir(exist_ok=True, parents=True, mode=0o700)
CONFIG = Path(os.getenv("XDG_CONFIG_HOME", Path.home() / ".config")) / "dubla"
KEY_FILE = CONFIG / "google.key"
URL = "https://texttospeech.googleapis.com/v1"
TYPES = {"Chirp 3 HD": (1_000_000, 900_000), "WaveNet": (4_000_000, 3_600_000)}
LOCAL = {
    "pf_dora": ("Kokoro", "Dora", "Feminina"),
    "pm_alex": ("Kokoro", "Alex", "Masculina"),
    "pm_santa": ("Kokoro", "Santa", "Masculina"),
}
VOICES = {
    **LOCAL,
    **{
        "pt-BR-Chirp3-HD-" + name: ("Chirp 3 HD", name, gender)
        for name, gender in [
            ("Aoede", "Feminina"),
            ("Charon", "Masculina"),
            ("Kore", "Feminina"),
            ("Fenrir", "Masculina"),
            ("Leda", "Feminina"),
            ("Orus", "Masculina"),
            ("Zephyr", "Feminina"),
            ("Puck", "Masculina"),
        ]
    },
    **{
        "pt-BR-Wavenet-" + key: ("WaveNet", "WaveNet " + key, gender)
        for key, gender in [
            ("A", "Feminina"),
            ("B", "Masculina"),
            ("C", "Feminina"),
            ("D", "Feminina"),
            ("E", "Masculina"),
        ]
    },
}


class Problem(Exception):
    """Displayable, safe error string."""


def credential():
    if os.getenv("GOOGLE_TTS_API_KEY"):
        return os.environ["GOOGLE_TTS_API_KEY"].strip()
    return KEY_FILE.read_text().strip() if KEY_FILE.exists() else ""


def google(method, key, **params):
    if not key:
        raise Problem("Conecte o Google Cloud para gerar a voz.")
    try:
        reply = requests.request(
            "GET" if method == "voices" else "POST",
            URL + "/" + method,
            headers={"X-Goog-Api-Key": key},
            timeout=(8, 60),
            allow_redirects=False,
            **params,
        )
        if reply.status_code == 429:
            raise Problem("O Google limitou as solicitações. Aguarde um minuto e tente novamente.")
        if reply.status_code in (400, 401, 403):
            raise Problem(
                "O Google recusou a solicitação. Confira a chave, a ativação da Cloud Text-to-Speech API e o faturamento do projeto."
            )
        if reply.status_code != 200:
            raise Problem("O Google não conseguiu gerar a resposta. Tente novamente mais tarde.")
        return reply.json()
    except (requests.RequestException, ValueError):
        raise Problem(
            "Não foi possível acessar o Google Cloud. Verifique a conexão e tente de novo."
        ) from None


def connect(key):
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise Problem("Informe uma chave de API válida.")
    available = google("voices", key, params={"languageCode": "pt-BR"}).get("voices", [])
    if not any(v.get("name") in VOICES for v in available):
        raise Problem("A conta não retornou vozes brasileiras compatíveis.")
    CONFIG.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp = KEY_FILE.with_suffix(".new")
    with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        f.write(key)
    tmp.replace(KEY_FILE)


def db():
    c = sqlite3.connect(DATA / "usage.db", timeout=8)
    c.execute(
        "CREATE TABLE IF NOT EXISTS usage (month TEXT, family TEXT, used INTEGER, external INTEGER, PRIMARY KEY(month,family))"
    )
    return c


def month():
    return dt.datetime.now(ZoneInfo("America/Los_Angeles")).strftime("%Y-%m")


def usage(family, extra=0, external=None):
    """A failed request might have consumed quota. Never refund it automatically."""
    ceiling, cap = TYPES[family]
    period = month()
    with db() as c:
        c.execute("BEGIN IMMEDIATE")
        used, other = c.execute(
            "SELECT used, external FROM usage WHERE month=? AND family=?", (period, family)
        ).fetchone() or (0, 0)
        if external is not None:
            other = external
        if extra and used + other + extra > cap:
            raise Problem(
                "Este texto ultrapassa o limite local do mês. Reduza o texto ou escolha outra família de voz."
            )
        if extra or external is not None:
            used += extra
            c.execute(
                "INSERT OR REPLACE INTO usage VALUES (?,?,?,?)", (period, family, used, other)
            )
    return dict(
        month=period,
        family=family,
        used=used,
        external=other,
        cap=cap,
        total=ceiling,
        remaining=max(0, cap - used - other),
    )


def cache(folder, name, text):
    tag = hashlib.sha256((name + "\n" + text).encode()).hexdigest()
    return folder / (tag + ".wav")


def cost(folder, name, lines):
    return sum(len(t) for t in set(lines) if t and not cache(folder, name, t).is_file())


def check_budget(folder, name, lines):
    if name not in VOICES:
        raise Problem("Selecione uma voz da lista.")
    if any(len(t.encode()) > 4900 for t in lines):
        raise Problem("Há uma fala muito longa. Encurte o trecho para continuar.")
    if name in LOCAL:
        return 0
    required = cost(folder, name, lines)
    if required > usage(VOICES[name][0])["remaining"]:
        raise Problem(
            "Não há saldo local para este texto. Reduza as falas ou escolha outra família de voz."
        )
    if required and not credential():
        raise Problem("Conecte o Google Cloud para gerar a voz.")
    return required


request_lock = threading.Lock()
last_request = 0.0


def synthesize(folder, name, text):
    global last_request
    dest = cache(folder, name, text)
    if dest.is_file():
        return dest
    if name in LOCAL:
        from .local_tts import make

        return make(dest, name, text)
    with request_lock:
        key = credential()
        if not key:
            raise Problem("Conecte o Google Cloud para continuar.")
        if dest.is_file():
            return dest
        time.sleep(max(0, last_request + 0.34 - time.monotonic()))
        usage(VOICES[name][0], len(text))
        last_request = time.monotonic()
        answer = google(
            "text:synthesize",
            key,
            json={
                "input": {"text": text},
                "voice": {"languageCode": "pt-BR", "name": name},
                "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24000},
            },
        )
    try:
        raw = base64.b64decode(answer["audioContent"], validate=True)
        with wave.open(io.BytesIO(raw), "rb") as w:
            if (
                w.getframerate() != 24000
                or w.getnchannels() != 1
                or w.getsampwidth() != 2
                or not w.getnframes()
            ):
                raise ValueError
        tmp = dest.with_suffix(".part")
        tmp.write_bytes(raw)
        tmp.replace(dest)
        return dest
    except (ValueError, KeyError, wave.Error, EOFError):
        raise Problem(
            "A voz retornada pelo Google estava incompleta. Confira o trecho antes de repetir."
        ) from None
