@echo off
REM Build DocForge.exe di Windows (jalankan dari folder ini)
setlocal
cd /d "%~dp0"

if not exist ".venv" (
    py -3 -m venv .venv
)
call .venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements-desktop.txt pyinstaller

pyinstaller --noconfirm --clean ^
  --name "DocForge" ^
  --windowed ^
  --add-data "..\docgen\static;static" ^
  --add-data "..\docgen\renderer.py;." ^
  --add-data "..\docgen\db.py;." ^
  --add-data "..\docgen\app.py;." ^
  --collect-all weasyprint ^
  --collect-all segno ^
  --paths "..\docgen" ^
  --hidden-import uvicorn.logging ^
  --hidden-import uvicorn.loops.auto ^
  --hidden-import uvicorn.protocols.http.auto ^
  --hidden-import uvicorn.protocols.websockets.auto ^
  --hidden-import webview.platforms.edgechromium ^
  desktop.py

echo.
echo Selesai: dist\DocForge\DocForge.exe
pause
