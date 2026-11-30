#!/usr/bin/env bash
# Jalankan portal: ./run.sh [port]
set -euo pipefail
cd "$(dirname "$0")"
PORT="${1:-8085}"
export ADMIN_TOKEN="${ADMIN_TOKEN:-}"
echo "[*] Token admin: lihat data/.admin_token"
exec python3 -m uvicorn app:app --host 0.0.0.0 --port "$PORT"
