#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
export SQLALCHEMY_DISABLE_CYEXTENSION=1

PYTHON_BIN="${PYTHON_BIN:-python3}"
if ! command -v "$PYTHON_BIN" >/dev/null 2>&1; then
  PYTHON_BIN="python"
fi

if [ ! -x ".venv/bin/python" ]; then
  echo "[ContestCV] Tao moi truong ao Python (.venv)..."
  "$PYTHON_BIN" -m venv .venv
fi

echo "[ContestCV] Kiem tra va cai dat thu vien..."
.venv/bin/python -m pip install -q -r requirements.txt

mkdir -p data

if [ ! -f "data/app.db" ] && [ -f "scripts/seed.py" ]; then
  echo "[ContestCV] Khoi tao du lieu mau (scripts/seed.py)..."
  .venv/bin/python -m scripts.seed
fi

echo "[ContestCV] Dang khoi dong server tai http://127.0.0.1:8000 ..."
exec .venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
