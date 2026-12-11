@echo off
setlocal
cd /d "%~dp0"
title PayPal Add Card

if not exist ".venv\Scripts\python.exe" (
  echo [!] Belum di-setup. Jalankan install_windows.bat dulu.
  pause
  exit /b 1
)

call .venv\Scripts\activate.bat
python paypal_addcard.py %*
set kode=%errorlevel%
echo.
echo Selesai dengan kode %kode%.
pause
exit /b %kode%
