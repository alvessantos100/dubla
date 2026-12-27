#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
umask 077

if [[ "$#" -gt 1 || ( "$#" -eq 1 && "$1" != --setup ) ]]; then
  echo "Uso: ./iniciar.sh [--setup]" >&2
  exit 2
fi

export DUBLA_DATA="${DUBLA_DATA:-$PWD/data}"
export HF_HOME="$DUBLA_DATA/hf"
export HF_HUB_OFFLINE=1 TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=3

for tool in ffmpeg ffprobe; do
  command -v "$tool" >/dev/null || { echo "Instale o FFmpeg antes de iniciar." >&2; exit 1; }
done

PY=.venv/bin/python
if [[ ! -x "$PY" ]]; then
  python3 -m venv .venv
fi
if ! "$PY" -c 'import av, fastapi, uvicorn, ctranslate2, sentencepiece, onnxruntime, misaki.espeak, requests, faster_whisper, yt_dlp, yt_dlp_ejs; assert int(av.__version__.split(".")[0]) <= 16' &>/dev/null; then
  echo 'Instalando as dependências do servidor…'
  "$PY" -m pip install -r requirements.txt
fi

if [[ ! -x tools/node_modules/.bin/deno ]]; then
  npm ci --prefix tools --no-audit --no-fund
fi
if [[ ! -f web/dist/index.html || web/package-lock.json -nt web/dist/index.html ]]; then
  npm ci --prefix web --no-audit --no-fund
  npm run build --prefix web
fi

if ! "$PY" download_models.py --check runtime; then
  if ! "$PY" download_models.py --check translation; then
    # PyTorch is only needed once to convert the translation model to INT8.
    "$PY" -m pip install 'transformers==4.48.0' 'safetensors>=0.5' sacremoses
    "$PY" -m pip install --index-url https://download.pytorch.org/whl/cpu 'torch==2.6.0+cpu'
  fi
  echo 'Preparando os modelos locais. O primeiro download pode levar alguns minutos.'
  "$PY" download_models.py
fi

if [[ "${1:-}" == --setup ]]; then
  echo 'Instalação concluída. Execute ./iniciar.sh para abrir o servidor.'
  exit 0
fi
echo 'Dubla disponível em http://127.0.0.1:8731'
exec "$PY" -m uvicorn server.app:app --host 127.0.0.1 --port 8731 --no-access-log
