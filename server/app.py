"""Run with one uvicorn worker, bound to loopback."""

import json
import logging
import os
import re
import shutil
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import media, model_files, voice, youtube
from .voice import DATA, ROOT, TYPES, VOICES, Problem

os.umask(0o077)


@asynccontextmanager
async def lifespan(_):
    restore_pending()
    yield


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
pool = ThreadPoolExecutor(max_workers=1)
jobs = DATA / "jobs"
jobs.mkdir(exist_ok=True, mode=0o700)
lock = threading.RLock()
stop = set()
live = set()
busy = {"queued", "preparing", "rendering"}
limit = 2 * 1024**3


@app.middleware("http")
async def local(request: Request, call_next):
    host = request.headers.get("host", "")
    if not re.fullmatch(r"(127\.0\.0\.1|localhost)(:\d{1,5})?", host):
        return Response(status_code=403)
    if request.url.path.startswith("/api/"):
        if request.headers.get("sec-fetch-site") not in ("same-origin", "none", None):
            return Response(status_code=403)
        if request.method not in ("GET", "HEAD"):
            if (
                request.headers.get("origin") not in (None, "http://" + host)
                or request.headers.get("x-dubla") != "studio"
            ):
                return Response(status_code=403)
    answer = await call_next(request)
    answer.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob: https://docs.cloud.google.com https://cloud.google.com; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    )
    answer.headers["X-Content-Type-Options"] = "nosniff"
    answer.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path.startswith("/api/"):
        answer.headers["Cache-Control"] = "no-store"
    return answer


@app.exception_handler(Problem)
async def problem(_, error):
    return JSONResponse({"detail": str(error)}, status_code=400)


@app.exception_handler(RequestValidationError)
async def invalid(_, error):
    return JSONResponse({"detail": "Confira as informações e tente novamente."}, status_code=422)


def folder_of(uid):
    if not re.fullmatch("[a-f0-9]{32}", uid) or not (jobs / uid / "job.json").exists():
        raise HTTPException(404, "Dublagem não encontrada.")
    return jobs / uid


def save(job):
    folder = jobs / job["id"]
    with lock:
        tmp = folder / "job.tmp"
        tmp.write_text(json.dumps(job, ensure_ascii=False))
        tmp.replace(folder / "job.json")


def read(uid):
    with lock:
        j = json.loads((folder_of(uid) / "job.json").read_text())
        if j["status"] in busy and uid not in live:
            j.update(
                status="review" if j.get("parts") else "error",
                error="Processamento interrompido. Você pode tentar novamente.",
            )
            save(j)
        return j


def summary(j):
    return {k: v for k, v in j.items() if k != "parts"}


def overview():
    return sorted(
        [summary(read(f.parent.name)) for f in jobs.glob("*/job.json")],
        key=lambda j: j["created"],
        reverse=True,
    )


def process(job, mode):
    uid = job["id"]
    folder = jobs / uid

    def update(stage, pct):
        if uid in stop:
            raise Problem("Processamento cancelado.")
        if pct != job["progress"] or stage != job["stage"]:
            job.update(status=mode, stage=stage, progress=pct)
            save(job)

    try:
        if mode == "preparing":
            update("Verificando vídeo", 1)
            duration, codec = media.inspect(folder)
            job.update(duration=duration, codec=codec)
            job["parts"] = media.prepare(folder, duration, update)
            job.update(status="review", stage="Revisar tradução", progress=100)
        else:
            media.render(folder, job, update)
            job.update(status="done", stage="Concluída", progress=100)
    except Exception as e:
        if not isinstance(e, Problem):
            logging.warning("Erro em %s (%s)", mode, type(e).__name__)
        job.update(
            status="review" if job.get("parts") else "error",
            error=str(e)
            if isinstance(e, Problem)
            else "Não foi possível concluir. Confira o espaço livre, os modelos e o arquivo original.",
        )
    finally:
        with lock:
            save(job)
            live.discard(uid)
            stop.discard(uid)


def schedule(job, mode):
    with lock:
        if job["id"] in live:
            raise Problem("Esta dublagem já está em andamento.")
        job.update(status="queued", mode=mode, stage="Na fila", progress=0, error="")
        live.add(job["id"])
        save(job)
        response = summary(job)
        pool.submit(process, job, mode)
        return response


def restore_pending():
    """Recover interrupted local work before the first request can read stale state."""
    with lock:
        for path in sorted(jobs.glob("*/job.json"), key=lambda f: f.stat().st_mtime):
            try:
                job = json.loads(path.read_text())
                uid = path.parent.name
                if (
                    not re.fullmatch("[a-f0-9]{32}", uid)
                    or job["id"] != uid
                    or job["status"] not in busy
                    or uid in live
                ):
                    continue
                mode = job.get("mode") or ("rendering" if job.get("parts") else "preparing")
                if not (path.parent / "source").is_file():
                    job.update(status="error", error="O vídeo original não foi encontrado.")
                    save(job)
                elif mode == "rendering" and job.get("voice") not in voice.LOCAL:
                    job.update(
                        status="review",
                        error="A geração online foi interrompida. Confira o saldo antes de continuar.",
                    )
                    save(job)
                else:
                    logging.info("Retomando trabalho local %s", uid)
                    schedule(job, mode)
            except (KeyError, ValueError, OSError, TypeError):
                logging.warning("Não foi possível reabrir o trabalho %s", path.parent.name)


@app.get("/api/status")
def status():
    return {
        "connected": bool(voice.credential()),
        "env": bool(os.getenv("GOOGLE_TTS_API_KEY")),
        "quotas": {f: voice.usage(f) for f in TYPES},
        "voices": [
            dict(id=k, family=v[0], name=v[1], gender=v[2], local=k in voice.LOCAL)
            for k, v in VOICES.items()
        ],
        "models": model_files.ready(media.MODELS),
    }


class Key(BaseModel):
    key: str = Field(min_length=10, max_length=256)


@app.get("/api/preview/{name}")
def preview(name: str):
    if name not in voice.LOCAL:
        raise HTTPException(404)
    directory = DATA / "previews"
    directory.mkdir(exist_ok=True)
    clip = voice.synthesize(
        directory,
        name,
        "Olá! Esta é uma prévia da minha voz. Vamos dublar seu vídeo em português do Brasil?",
    )
    return FileResponse(clip, media_type="audio/wav")


@app.post("/api/google")
def configure(body: Key):
    if os.getenv("GOOGLE_TTS_API_KEY"):
        raise Problem("A chave já foi definida no ambiente.")
    voice.connect(body.key.strip())
    return status()


@app.delete("/api/google")
def disconnect():
    if os.getenv("GOOGLE_TTS_API_KEY"):
        raise Problem("A chave está definida no ambiente.")
    with lock:
        if live:
            raise Problem("Aguarde até o processamento terminar.")
        voice.KEY_FILE.unlink(missing_ok=True)
    return status()


class Adjustment(BaseModel):
    family: str
    external: int = Field(ge=0, le=100000000)


@app.post("/api/quota")
def adjust(body: Adjustment):
    if body.family not in TYPES:
        raise Problem("Família inválida.")
    voice.usage(body.family, external=body.external)
    return status()


@app.get("/api/jobs")
def list_jobs():
    with lock:
        return overview()


@app.post("/api/jobs")
async def upload(request: Request, name: str, voice_id: str, output: str):
    if not status()["models"]:
        raise Problem("Faltam os modelos locais. Execute iniciar.sh para instalar.")
    if voice_id not in VOICES or output not in ("mp3", "mp4"):
        raise Problem("Confira a voz e o formato.")
    if Path(name).suffix.lower() not in (".mp4", ".webm", ".mov", ".mkv"):
        raise Problem("Selecione um arquivo MP4, MOV, MKV ou WebM.")
    if (
        not request.headers.get("content-length", "").isdigit()
        or not 0 < int(request.headers["content-length"]) <= limit
    ):
        raise Problem("O vídeo deve ter até 2 GB e não pode estar vazio.")
    if shutil.disk_usage(DATA).free < int(request.headers["content-length"]) + 1024**3:
        raise Problem("Libere espaço para o vídeo e para o áudio temporário.")
    uid = uuid.uuid4().hex
    folder = jobs / uid
    folder.mkdir(mode=0o700)
    size = 0
    try:
        with (folder / "source").open("wb") as f:
            async for chunk in request.stream():
                size += len(chunk)
                if size > limit:
                    raise Problem("Arquivo maior que 2 GB.")
                f.write(chunk)
        if not size:
            raise Problem("Arquivo vazio.")
        return schedule(
            dict(
                id=uid,
                name=Path(name).name[:240],
                size=size,
                voice=voice_id,
                format=output,
                created=time.time(),
                parts=[],
                duration=0,
            ),
            "preparing",
        )
    except BaseException:
        if uid not in live:
            shutil.rmtree(folder, ignore_errors=True)
        raise


@app.get("/api/jobs/{uid}")
def detail(uid: str):
    return read(uid)


class Revision(BaseModel):
    lines: list[str]
    voice: str
    format: str


def revise(j, body):
    if j["status"] != "review":
        raise Problem("A tradução ainda não está disponível para edição.")
    if body.voice not in VOICES or body.format not in ("mp3", "mp4"):
        raise Problem("Confira a voz e o formato.")
    if len(body.lines) != len(j["parts"]):
        raise Problem("Quantidade de falas incorreta.")
    lines = [s.strip() for s in body.lines]
    if not any(lines) or any(len(t.encode()) > 4900 for t in lines):
        raise Problem("Mantenha pelo menos uma fala e verifique o tamanho dos trechos.")
    j.update(voice=body.voice, format=body.format)
    for p, t in zip(j["parts"], lines):
        p["pt"] = t
    return lines


@app.post("/api/jobs/{uid}/save")
def edit(uid: str, body: Revision):
    with lock:
        j = read(uid)
        lines = revise(j, body)
        save(j)
        return {"count": voice.cost(jobs / uid, j["voice"], lines)}


@app.post("/api/jobs/{uid}/generate")
def generate(uid: str, body: Revision):
    with lock:
        j = read(uid)
        lines = revise(j, body)
        voice.check_budget(jobs / uid, body.voice, lines)
        return schedule(j, "rendering")


@app.post("/api/jobs/{uid}/retry")
def retry(uid: str):
    with lock:
        j = read(uid)
        if j["status"] != "error":
            raise Problem("Não é possível reiniciar esta dublagem.")
        return schedule(j, "preparing")


@app.post("/api/jobs/{uid}/cancel")
def cancel(uid: str):
    with lock:
        if uid in live:
            stop.add(uid)
        return summary(read(uid))


@app.delete("/api/jobs/{uid}")
def remove(uid: str):
    with lock:
        if uid in live:
            raise Problem("Cancele o processamento antes de excluir.")
        shutil.rmtree(folder_of(uid))
        return {"deleted": True}


@app.get("/api/jobs/{uid}/file/{kind}")
def download(uid: str, kind: str, inline: bool = False):
    j = read(uid)
    folder = jobs / uid
    base = (re.sub(r"[^\w -]", "_", Path(j["name"]).stem)[:48].strip() or "dubla") + "-pt-BR"
    if kind == "srt" and j["parts"]:
        from urllib.parse import quote

        return Response(
            media.subtitles(j["parts"]),
            media_type="text/plain; charset=utf-8",
            headers={"Content-Disposition": "attachment; filename*=UTF-8''" + quote(base + ".srt")},
        )
    if kind == "source":
        return FileResponse(
            folder / "source",
            filename=j["name"],
            content_disposition_type="inline",
            media_type={
                ".webm": "video/webm",
                ".mkv": "video/x-matroska",
                ".mov": "video/quicktime",
            }.get(Path(j["name"]).suffix.lower(), "video/mp4"),
        )
    if kind == "audio" and j["status"] == "done" and (folder / "dub.mp3").exists():
        return FileResponse(folder / "dub.mp3", filename=base + ".mp3")
    if kind == "result" and j["status"] == "done":
        return FileResponse(
            folder / ("dub." + j["format"]),
            filename=base + "." + j["format"],
            content_disposition_type="inline" if inline else "attachment",
        )
    raise HTTPException(404, "Arquivo indisponível.")


app.include_router(youtube.router)


@app.post("/api/youtube/{uid}/dub")
def import_youtube(uid: str):
    with youtube.guard:
        item, source = youtube.ready(uid)
        if not status()["models"]:
            raise Problem("Faltam os modelos de dublagem. Execute iniciar.sh.")
        key = uuid.uuid4().hex
        folder = jobs / key
        folder.mkdir(mode=0o700)
        try:
            os.link(source, folder / "source")
            return schedule(
                dict(
                    id=key,
                    name=item["title"] + ".mp4",
                    size=item["size"],
                    voice="pf_dora",
                    format="mp4",
                    created=time.time(),
                    parts=[],
                    duration=item["duration"],
                ),
                "preparing",
            )
        except Exception:
            if key not in live:
                shutil.rmtree(folder, ignore_errors=True)
            raise


app.mount("/", StaticFiles(directory=ROOT / "web" / "dist", html=True, check_dir=False), name="web")
