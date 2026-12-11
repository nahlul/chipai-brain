@echo off
setlocal
cd /d "%~dp0"
title Setup PayPal Add Card

echo ============================================
echo   Setup sekali jalan
echo ============================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo [!] Python tidak ditemukan.
  echo     Install dulu dari https://www.python.org/downloads/windows/
  echo     Saat install, centang "Add python.exe to PATH".
  echo.
  pause
  exit /b 1
)

echo [1/3] Membuat virtual environment...
if not exist ".venv" py -3 -m venv .venv
if errorlevel 1 goto :gagal

echo [2/3] Install dependensi...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip --quiet
python -m pip install -r requirements.txt
if errorlevel 1 goto :gagal

echo [3/3] Siapkan file konfigurasi...
if not exist ".env" (
  copy /y ".env.example" ".env" >nul
  echo     .env dibuat dari contoh - isi datanya sebelum menjalankan.
)

echo.
echo ============================================
echo   Selesai. Langkah berikutnya:
echo   1. Buka file .env (Notepad) dan isi datanya
echo   2. Klik dua kali jalankan.bat
echo ============================================
echo.
pause
exit /b 0

:gagal
echo.
echo [!] Setup gagal. Baca pesan error di atas.
pause
exit /b 1
