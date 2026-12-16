#!/usr/bin/env bash
# Setup sekali jalan: venv, dependensi, browser, .env, API key.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
.venv/bin/patchright install chromium
[ -f .env ] || cp .env.example .env
.venv/bin/python - <<'PY'
import secrets, pathlib
p = pathlib.Path(".env"); s = p.read_text()
if "AGENT_API_KEY=pk_" not in s:
    key = "pk_" + secrets.token_urlsafe(32)
    s = s.replace("AGENT_API_KEY=", f"AGENT_API_KEY={key}")
    p.write_text(s)
    print("API key admin:", key)
PY
echo "[*] Selesai. Jalankan: ./runner.sh web   atau   ./runner.sh bot"
