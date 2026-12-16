@echo off
cd /d "%~dp0"
echo [*] membuat virtualenv...
python -m venv .venv
call .venv\Scripts\activate.bat
python -m pip install -q --upgrade pip
pip install -q -r requirements.txt
python -m patchright install chromium
if not exist wordlist.txt copy wordlist-contoh.txt wordlist.txt
echo.
echo [OK] selesai. Jalankan: jalan.bat
pause
