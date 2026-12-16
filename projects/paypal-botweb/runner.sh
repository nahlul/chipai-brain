#!/usr/bin/env bash
# Jalankan web atau bot: ./runner.sh web [port] | ./runner.sh bot
set -euo pipefail
cd "$(dirname "$0")"
MODE="${1:-web}"
if [ ! -x ".venv/bin/python" ]; then
  echo "[*] venv belum ada, jalankan: bash setup.sh"
  exit 1
fi
if [ "$MODE" = "bot" ]; then
  exec .venv/bin/python bot.py
fi
PORT="${2:-8099}"
exec .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port "$PORT"
