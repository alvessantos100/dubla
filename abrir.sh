#!/usr/bin/env bash
set -eu
cd -- "$(dirname -- "$0")"
url="http://127.0.0.1:8731"
pronto() {
  curl -fsS --max-time 2 --noproxy '*' "$url/api/status" 2>/dev/null | grep -q '"pf_dora"'
}
if pronto; then
  xdg-open "$url" >/dev/null 2>&1
  exit 0
fi
umask 077
mkdir -p data
pid=''
if ! ./servico.sh >>data/dubla.log 2>&1; then
  # Desktops without systemd --user can still start a detached local server.
  setsid ./iniciar.sh </dev/null >>data/dubla.log 2>&1 &
  pid=$!
fi
for _ in $(seq 1 90); do
  if pronto; then
    xdg-open "$url" >/dev/null 2>&1
    exit 0
  fi
  if [[ -n "$pid" ]] && ! kill -0 "$pid" 2>/dev/null; then break; fi
  sleep 1
done
echo "Não foi possível abrir o estúdio. Consulte data/dubla.log."
if command -v notify-send >/dev/null; then
  notify-send "Dubla" "Não foi possível abrir o estúdio. Consulte data/dubla.log."
fi
exit 1
