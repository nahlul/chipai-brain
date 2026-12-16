#!/usr/bin/env bash
# Pasang sekali di laptop. Butuh Python 3.10+ dan Google Chrome terpasang.
set -euo pipefail
cd "$(dirname "$0")"
echo "[*] membuat virtualenv…"
python3 -m venv .venv 2>/dev/null || python -m venv .venv
. .venv/bin/activate 2>/dev/null || . .venv/Scripts/activate
python -m pip install -q --upgrade pip
pip install -q -r requirements.txt
echo "[*] memasang browser Chromium untuk patchright…"
python -m patchright install chromium || true
[ -f .env ] || cp .env.example .env 2>/dev/null || true
[ -f wordlist.txt ] || cp wordlist-contoh.txt wordlist.txt
echo
echo "[✓] selesai. Jalankan:  python cli.py"
