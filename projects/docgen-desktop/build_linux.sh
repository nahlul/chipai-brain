#!/usr/bin/env bash
# Build binary DocForge untuk Linux
set -euo pipefail
cd "$(dirname "$0")"

python3 -m venv .venv 2>/dev/null || true
source .venv/bin/activate
pip install -q --upgrade pip
pip install -q -r requirements-desktop.txt pyinstaller

pyinstaller --noconfirm --clean \
  --name "DocForge" \
  --add-data "../docgen/static:static" \
  --add-data "../docgen/renderer.py:." \
  --add-data "../docgen/db.py:." \
  --add-data "../docgen/app.py:." \
  --collect-all weasyprint \
  --collect-all segno \
  --paths "../docgen" \
  --hidden-import uvicorn.logging \
  --hidden-import uvicorn.loops.auto \
  --hidden-import uvicorn.protocols.http.auto \
  --hidden-import uvicorn.protocols.websockets.auto \
  desktop.py

echo "Selesai: dist/DocForge/DocForge"
