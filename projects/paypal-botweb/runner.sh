#!/usr/bin/env bash
# Jalankan bot Telegram. Pakai systemd untuk produksi: paypal-botweb-bot.service
set -euo pipefail
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || { echo "[*] jalankan dulu: bash setup.sh"; exit 1; }
exec .venv/bin/python bot.py
