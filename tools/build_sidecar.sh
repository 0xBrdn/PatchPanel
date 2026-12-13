#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
python -m PyInstaller --noconfirm packaging/patchpanel_sidecar.spec
test -f dist/patchpanel-runtime/patchpanel-sidecar || test -f dist/patchpanel-runtime/patchpanel-sidecar.exe
echo "sidecar build ok"
