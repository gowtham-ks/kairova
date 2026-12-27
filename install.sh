#!/bin/sh
set -e
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
[ -f .env ] || cp .env.example .env
mkdir -p storage config
chmod 700 config
PYTHONPATH=. .venv/bin/python scripts/set_password.py
echo "Start: .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000"
echo "Then open http://127.0.0.1:8000/ui"
