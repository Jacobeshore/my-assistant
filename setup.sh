#!/bin/bash
# Run once. Everything installs inside this folder.
set -e
cd "$(dirname "$0")"
PY=""
for v in python3.12 python3.13 python3.11 python3; do
  if command -v $v >/dev/null && $v -c 'import sys; sys.exit(not (3,11) <= sys.version_info[:2] <= (3,13))'; then PY=$v; break; fi
done
if [ -z "$PY" ]; then echo "You need Python 3.11, 3.12 or 3.13: https://www.python.org/downloads/"; exit 1; fi
command -v claude >/dev/null || echo "Note: Claude Code wasn't found. Install it and sign in before you start."
echo "Using $($PY --version)"
$PY -m venv .venv
.venv/bin/pip install --quiet --upgrade pip
.venv/bin/pip install -r requirements.txt
mkdir -p models
BASE=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -f models/$f ] || { curl -fL --progress-bar -o models/$f.part $BASE/$f && mv models/$f.part models/$f; }
done
echo "Ready. Start it with: ./run.sh"
