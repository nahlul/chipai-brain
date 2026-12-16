"""Login Telegram Web sekali di awal: QR atau nomor HP, sesi disimpan di profil.

Dipakai oleh `main.py` sebelum menu mode. Sesi dicek dengan `is_logged_in`
(teks halaman + daftar chat), bukan hitungan input yang bisa positif palsu.
"""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import os

from config import PROJECT_ROOT, Settings
from core.logger import log

# Login dianggap sah bila halaman bukan layar login DAN ada minimal satu chat.
LOGGED_IN_JS = """() => {
  const t = (document.body.innerText || '').toLowerCase();
  if (t.includes('sign in to telegram') || t.includes('log in by qr code')
      || t.includes('log in by phone number')) return false;
  return document.querySelectorAll('.chatlist-chat').length > 0;
}"""

QR_BUTTON_JS = """() => {
  const b = [...document.querySelectorAll('a,button')]
    .find(x => x.innerText.includes('LOG IN BY QR CODE'));
  if (!b) return false;
  b.click();
  return true;
}"""


def profile_dir(settings: Settings) -> Path:
    """Folder profil browser Telegram (dipakai bersama oleh bot dan web)."""
    custom = os.getenv("TG_PROFILE", "").strip()
    if custom:
        return Path(custom).expanduser()
    return PROJECT_ROOT / "data" / "tg_profile"


def is_logged_in(page: Any) -> bool:
    try:
        return bool(page.evaluate(LOGGED_IN_JS))
    except Exception:  # noqa: BLE001
        return False


def wait_logged_in(page: Any, timeout: int, poll_ms: int = 5000) -> bool:
    """Tunggu sampai daftar chat muncul, lalu verifikasi 20 detik lagi."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        if is_logged_in(page):
            page.wait_for_timeout(20000)
            return is_logged_in(page)
        page.wait_for_timeout(poll_ms)
    return False


def open_web(page: Any, settings: Settings) -> None:
    page.goto(settings.telegram_web_url, wait_until="load", timeout=90000)
    page.wait_for_timeout(10000)


def show_qr(page: Any, settings: Settings, path: Path | None = None) -> str:
    """Klik 'LOG IN BY QR CODE' dan simpan gambar QR (canvas ke-3)."""
    page.evaluate(QR_BUTTON_JS)
    page.wait_for_timeout(5000)
    target = path or (PROJECT_ROOT / "data" / "tg_qr.png")
    try:
        page.locator("canvas").nth(2).screenshot(path=str(target))
        return str(target)
    except Exception as exc:  # noqa: BLE001
        log("tg", f"gagal ambil QR: {exc}", status="warn")
        return ""


def capture_qr(page: Any, path: Path | None = None) -> str:
    """Ambil ulang gambar QR (token Telegram berganti tiap ~30 detik)."""
    target = path or (PROJECT_ROOT / "data" / "tg_qr.png")
    try:
        page.locator("canvas").nth(2).screenshot(path=str(target))
        return str(target)
    except Exception as exc:  # noqa: BLE001
        log("tg", f"gagal ambil QR: {exc}", status="warn")
        return ""


def login_flow(page: Any, settings: Settings, minutes: int = 10) -> bool:
    """Buka Telegram Web, tampilkan QR, tunggu user scan sampai login terdeteksi."""
    open_web(page, settings)
    if is_logged_in(page):
        log("tg", "sesi Telegram Web masih aktif")
        return True
    qr = show_qr(page, settings)
    if qr:
        log("tg", f"QR disimpan di {qr} — scan dari HP (Settings → Devices → Add Device)")
    else:
        log("tg", "QR tidak bisa diambil; login manual di jendela browser", status="warn")
    ok = wait_logged_in(page, timeout=minutes * 60)
    if ok:
        log("tg", "login Telegram Web terdeteksi dan stabil")
    else:
        log("tg", f"login tidak terdeteksi dalam {minutes} menit", status="warn")
    return ok
