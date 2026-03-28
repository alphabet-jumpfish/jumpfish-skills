#!/usr/bin/env bash

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_PYTHON="$ROOT_DIR/.venv/bin/python"
PORT="${1:-8001}"

cd "$ROOT_DIR"

if [ ! -x "$VENV_PYTHON" ]; then
  python3 -m venv .venv
  "$ROOT_DIR/.venv/bin/pip" install -r requirements.txt
fi

"$VENV_PYTHON" manage.py migrate
"$VENV_PYTHON" manage.py runserver "127.0.0.1:${PORT}"
