#!/usr/bin/env bash
# Run Dubla in the desktop user's own service manager, independent of a terminal.
set -eu
cd -- "$(dirname -- "$0")"
if systemctl --user is-active --quiet dubla-studio.service; then exit 0; fi
exec systemd-run --user --unit=dubla-studio.service --collect \
  --description="Dubla - estúdio local de dublagem" --working-directory="$PWD" \
  --property=Restart=on-failure --property=RestartSec=4 \
  --property=UMask=0077 --property=TimeoutStopSec=20 \
  --setenv="PATH=$PATH" "$PWD/iniciar.sh"
