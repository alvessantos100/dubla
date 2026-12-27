"""Download pinned public checkpoints to the studio's local model directory."""

import argparse
import hashlib
import os
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

from server.model_files import TRANSLATION, ready

root = Path(__file__).resolve().parent
data = Path(os.getenv("DUBLA_DATA", root / "data"))
models = {
    "kokoro": (
        "onnx-community/Kokoro-82M-v1.0-ONNX",
        "1939ad2a8e416c0acfeecc08a694d14ef25f2231",
        "tokenizer.json voices/pf_dora.bin voices/pm_alex.bin voices/pm_santa.bin onnx/model_quantized.onnx",
    ),
    "whisper": (
        "Systran/faster-whisper-small.en",
        "d1d751a5f8271d482d14ca55d9e2deeebbae577f",
        "config.json tokenizer.json vocabulary.txt model.bin",
    ),
    "opus": (
        "Helsinki-NLP/opus-mt-tc-big-en-pt",
        "9f2863d807ecf91a374bdbecb8d01e402e90622e",
        "config.json generation_config.json source.spm target.spm vocab.json tokenizer_config.json special_tokens_map.json model.safetensors",
    ),
}


def get(args):
    dirname, file = args
    repo, rev, _ = models[dirname]
    dest = data / "models" / dirname / file
    if dest.exists() and dest.stat().st_size:
        return
    dest.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    tmp = dest.with_name(dest.name + ".part")
    for i in range(4):
        try:
            with requests.get(
                f"https://huggingface.co/{repo}/resolve/{rev}/{file}",
                stream=True,
                timeout=(20, 120),
            ) as response:
                response.raise_for_status()
                digest = hashlib.sha256()
                with tmp.open("wb") as out:
                    for chunk in response.iter_content(1024 * 1024):
                        digest.update(chunk)
                        out.write(chunk)
                expected = next(
                    (
                        h.headers["x-linked-etag"].strip('"')
                        for h in response.history
                        if "x-linked-etag" in h.headers
                    ),
                    "",
                )
                if len(expected) == 64 and expected != digest.hexdigest():
                    raise ValueError("Download incompleto")
            tmp.replace(dest)
            print(dirname, file, dest.stat().st_size, flush=True)
            return
        except Exception as e:
            print(file, str(e)[:90], flush=True)
            if i == 3:
                raise RuntimeError(file) from None
            time.sleep(3 * (i + 1))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", choices=["runtime", "translation"])
    args = parser.parse_args()
    folder = data / "models"
    if args.check:
        ok = ready(folder) if args.check == "runtime" else ready(folder, TRANSLATION)
        raise SystemExit(0 if ok else 1)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(get, [(d, f) for d, (_, _, names) in models.items() for f in names.split()]))
    if not ready(folder, TRANSLATION):
        os.environ.setdefault("HF_HOME", str(data / "hf"))
        from ctranslate2.converters import TransformersConverter

        converter = TransformersConverter(str(data / "models/opus"))
        converter.convert(str(data / "models/opus-int8"), quantization="int8", force=True)
    if not ready(folder):
        raise RuntimeError("Faltam arquivos dos modelos. Execute ./iniciar.sh novamente.")
