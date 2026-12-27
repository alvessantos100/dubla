"""Public, individual YouTube video imports, with no browser session or cookies."""

import json
import re
import shutil
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import parse_qs, urlsplit

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from . import media
from .voice import DATA, ROOT, Problem

router = APIRouter(prefix="/api/youtube")
directory = DATA / "youtube"
directory.mkdir(exist_ok=True, mode=0o700)
guard = threading.RLock()
worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="youtube")
active = {}
LIMIT = 2 * 1024**3
HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
    "www.youtu.be",
    "youtube-nocookie.com",
    "www.youtube-nocookie.com",
}
BAD_URL = "Use um link de um vídeo do YouTube, como youtube.com/watch?v=… ou youtu.be/…"


def video_id(value):
    url = value.strip()
    if "://" not in url:
        url = "https://" + url
    try:
        u = urlsplit(url)
        if u.scheme not in ("http", "https") or u.netloc.lower() not in HOSTS:
            raise Problem(BAD_URL)
        path = u.path.strip("/")
        if u.hostname in ("youtu.be", "www.youtu.be"):
            key = path
        elif path == "watch":
            key = parse_qs(u.query).get("v", [""])[0]
        elif path.startswith(("shorts/", "live/", "embed/", "v/")):
            key = path.split("/", 1)[1]
        else:
            raise Problem(BAD_URL)
    except ValueError:
        raise Problem(BAD_URL) from None
    if not re.fullmatch("[a-zA-Z0-9_-]{11}", key):
        raise Problem(BAD_URL)
    return key


def video_title(title):
    cleaned = re.sub(r'[\x00-\x1f\x7f/\\:*?"<>|\u202a-\u202e\u2066-\u2069]', " ", title)
    return " ".join(cleaned.split()).strip(". ")[:60] or "Vídeo do YouTube"


def file_dir(uid):
    if not re.fullmatch("[a-f0-9]{32}", uid) or not (directory / uid / "item.json").is_file():
        raise HTTPException(404, "Download não encontrado.")
    return directory / uid


def save(item):
    with guard:
        path = directory / item["id"] / "item.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(item, ensure_ascii=False))
        tmp.replace(path)


def read(uid):
    with guard:
        obj = json.loads((file_dir(uid) / "item.json").read_text())
        if uid not in active and obj["state"] in {"queued", "running"}:
            obj.update(state="failed", message="Download interrompido. Tente novamente.")
            save(obj)
        return obj


def public_video(info):
    if info.get("is_live") or info.get("live_status") in ("is_live", "is_upcoming", "post_live"):
        raise Problem("Aguarde até que a transmissão esteja disponível como vídeo.")
    if (
        info.get("availability") not in (None, "public", "unlisted")
        or info.get("age_limit", 0) >= 18
    ):
        raise Problem("Este vídeo exige autorização ou login. Use um link público disponível.")
    if info.get("has_drm") is True:
        raise Problem("Este vídeo tem proteção contra cópia.")
    if (info.get("duration") or 0) > 7200:
        raise Problem("O limite por vídeo é de 2 horas.")
    if (info.get("filesize") or 0) > LIMIT:
        raise Problem("O vídeo ultrapassa 2 GB. Escolha uma resolução menor.")
    if (
        info.get("track")
        and info.get("artist")
        and "creative commons" not in (info.get("license") or "").lower()
    ):
        raise Problem(
            "O vídeo foi identificado como uma faixa musical. Importe um vídeo de fala autorizado."
        )


def friendly(err):
    s = str(err).lower()
    if "not a bot" in s or "sign in" in s or "login" in s or "private video" in s:
        return "O YouTube exige login ou verificação para este vídeo. Tente outro link público ou use o arquivo no Estúdio."
    if "requested format" in s or "no video formats" in s:
        return "Nenhum MP4 compatível nessa qualidade. Tente outra resolução ou outro vídeo."
    if "unavailable" in s or "not available" in s:
        return "O vídeo está indisponível. Confira se o link abre sem login."
    if "403" in s or "429" in s:
        return "O YouTube recusou a transferência. Tente de novo mais tarde."
    if "timed out" in s or "resolve" in s or "connection" in s or "network" in s:
        return "Falha na conexão com o YouTube. Confira a internet e tente de novo."
    return "Não foi possível baixar o vídeo. Confira o link, a disponibilidade e o espaço em disco."


def fetch(folder, item, update, stopped):
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadCancelled

    requested = item["quality"]
    height = f"[height<={requested}]"
    # Prefer direct MP4 streams with AVC and AAC. A lower resolution is allowed.
    selector = (
        f"bv[ext=mp4][vcodec^=avc1]{height}[protocol=https]+ba[ext=m4a][protocol=https]/"
        f"b[ext=mp4]{height}[protocol=https]/bv[ext=mp4]{height}[protocol=https]+ba[ext=m4a][protocol=https]/"
        f"b[ext=mp4]{height}"
    )
    counter = {}
    error = []

    def check(info, *, incomplete=False):
        if stopped.is_set():
            raise DownloadCancelled()
        if not incomplete:
            try:
                public_video(info)
            except Problem as exc:
                error.append(exc)
                raise DownloadCancelled() from None
            update(
                title=video_title(info.get("title") or item["key"]),
                channel=info.get("channel") or "",
                duration=info.get("duration") or 0,
                message="Preparando MP4",
            )

    def progress(report):
        if stopped.is_set():
            raise DownloadCancelled()
        if report["status"] not in ("downloading", "finished"):
            return
        n = report.get("downloaded_bytes") or 0
        counter[report.get("filename", "")] = n
        total = sum(counter.values())
        if total > LIMIT or (report.get("total_bytes") or 0) > LIMIT:
            error.append(Problem("O arquivo ultrapassa 2 GB. Escolha uma qualidade menor."))
            raise DownloadCancelled()
        info = report.get("info_dict") or {}
        audio = info.get("vcodec") == "none"
        separate = info.get("acodec") == "none"
        size = report.get("total_bytes") or report.get("total_bytes_estimate") or 0
        frac = min(n / size, 1) if size else 0
        pos = 80 + 15 * frac if audio else (79 if separate else 95) * frac
        update(
            size=total,
            percent=max(3, int(pos)),
            message="Baixando áudio" if audio else "Baixando vídeo",
        )

    class Quiet:
        def debug(self, *_):
            pass

        def warning(self, *_):
            pass

        def error(self, *_):
            pass

    opts = dict(
        format=selector,
        merge_output_format="mp4",
        outtmpl=str(folder / "media.%(ext)s"),
        noplaylist=True,
        quiet=True,
        no_warnings=True,
        noprogress=True,
        no_color=True,
        ignoreconfig=True,
        logger=Quiet(),
        cachedir=False,
        allowed_extractors=["youtube"],
        retries=2,
        extractor_retries=1,
        fragment_retries=2,
        socket_timeout=18,
        match_filter=check,
        max_filesize=LIMIT,
        progress_hooks=[progress],
        postprocessor_hooks=[lambda _: update(message="Unindo vídeo e áudio", percent=96)],
        allow_unplayable_formats=False,
    )
    deno = ROOT / "tools/node_modules/.bin/deno"
    if deno.is_file():
        opts["js_runtimes"] = {"deno": {"path": str(deno)}}
    try:
        with YoutubeDL(opts) as ydl:
            info = ydl.extract_info("https://www.youtube.com/watch?v=" + item["key"], download=True)
    except DownloadCancelled:
        if error:
            raise error[0]
        raise Problem("Download cancelado.") from None
    if not info or info.get("id") != item["key"] or not (folder / "media.mp4").is_file():
        raise Problem(
            "O MP4 não foi recebido. Tente outra resolução ou verifique o limite de 2 GB."
        )
    (folder / "media.mp4").replace(folder / "source")
    return info


def run(item, event):
    uid = item["id"]
    folder = directory / uid
    last = 0.0

    def update(**vals):
        nonlocal last
        if event.is_set():
            raise Problem("Download cancelado.")
        if "percent" in vals:
            vals["percent"] = max(vals["percent"], item["percent"])
        force = vals.get("message") != item["message"]
        item.update(vals, state="running")
        if force or time.monotonic() - last > 0.35:
            save(item)
            last = time.monotonic()

    try:
        update(message="Consultando o YouTube", percent=1)
        if shutil.disk_usage(folder).free < 2 * LIMIT + 128 * 1024**2:
            raise Problem("Libere pelo menos 4,2 GB de espaço para o download e a montagem.")
        info = fetch(folder, item, update, event)
        update(percent=98, message="Verificando o MP4")
        size = (folder / "source").stat().st_size
        if size > LIMIT:
            raise Problem("Arquivo maior que 2 GB. Escolha uma resolução menor.")
        duration, _ = media.inspect(folder)
        item.update(
            title=video_title(info.get("title") or item["key"]),
            duration=duration,
            channel=info.get("channel") or "",
            height=info.get("height") or None,
            size=size,
            state="ready",
            message="Pronto",
            percent=100,
        )
    except Exception as e:
        item.update(state="failed", message=str(e) if isinstance(e, Problem) else friendly(e))
    finally:
        with guard:
            if event.is_set():
                item.update(state="cancelled", message="Download cancelado.")
            try:
                for f in folder.iterdir():
                    if (
                        f.is_file()
                        and f.name != "item.json"
                        and not (f.name == "source" and item["state"] == "ready")
                    ):
                        f.unlink(missing_ok=True)
                save(item)
            finally:
                active.pop(uid, None)


class Link(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    quality: int = 720


@router.post("")
def start(body: Link):
    key = video_id(body.url)
    if body.quality not in (360, 480, 720, 1080):
        raise Problem("Qualidade inválida.")
    with guard:
        if len(active) >= 4:
            raise Problem("A fila está cheia. Aguarde um dos downloads terminar.")
        for uid in active:
            previous = read(uid)
            if previous["key"] == key and previous["quality"] == body.quality:
                return previous
        uid = uuid.uuid4().hex
        (directory / uid).mkdir(mode=0o700)
        item = dict(
            id=uid,
            key=key,
            quality=body.quality,
            state="queued",
            title="Vídeo do YouTube",
            duration=0,
            channel="",
            size=0,
            percent=0,
            message="Na fila",
            created=time.time(),
        )
        save(item)
        active[uid] = threading.Event()
        worker.submit(run, item.copy(), active[uid])
        return item


@router.get("")
def listing():
    with guard:
        return sorted(
            (read(f.parent.name) for f in directory.glob("*/item.json")),
            key=lambda x: x["created"],
            reverse=True,
        )


@router.post("/{uid}/cancel")
def cancel(uid: str):
    with guard:
        if uid in active:
            active[uid].set()
        return read(uid)


@router.delete("/{uid}")
def delete(uid: str):
    with guard:
        if uid in active:
            raise Problem("Aguarde o cancelamento do download.")
        shutil.rmtree(file_dir(uid))
        return {"deleted": True}


def ready(uid):
    item = read(uid)
    path = file_dir(uid) / "source"
    if item["state"] != "ready" or not path.is_file():
        raise Problem("O vídeo ainda não está disponível.")
    return item, path


@router.get("/{uid}/mp4")
def mp4(uid: str, inline: bool = False):
    item, path = ready(uid)
    return FileResponse(
        path,
        media_type="video/mp4",
        filename=item["title"] + ".mp4",
        content_disposition_type="inline" if inline else "attachment",
    )
