#!/usr/bin/env python3
"""paypal-flow — login PayPal, lewati OTP lewat temp mail, tambah kartu, lapor Telegram."""

from __future__ import annotations

import sys

import typer

from config import Settings, load_settings
from core import prompt
from core.logger import new_run_id, setup_logging
from runner import run_manual, run_wordlist

app = typer.Typer(add_completion=False, help="PayPal auto-flow: manual atau wordlist.")

# Deteksi sesi Telegram Web yang benar-benar sudah login.
# Jangan pakai hitungan `div.input-field-input`: layar login pun sudah punya 2
# (pemilih negara + nomor telepon), jadi itu positif palsu.
LOGGED_IN_JS = """() => {
  const t = (document.body.innerText || '').toLowerCase();
  if (t.includes('sign in to telegram')) return false;
  const chat = document.querySelector('#column-left .chatlist, .chatlist, .chatlist-parts');
  return Boolean(chat && document.querySelectorAll('.chatlist-chat').length > 0);
}"""


def ask_mode() -> str:
    print("\nMau isi manual atau sesuai wordlist?")
    print("  [1] Manual")
    print("  [2] Sesuai wordlist")
    for _ in range(3):
        choice = prompt.ask("Pilihan (1/2): ")
        if choice in ("1", "2"):
            return choice
        if not choice:
            break
        print("  Masukkan 1 atau 2.")
    return ""


@app.command()
def add(
    email: str = typer.Option(..., "--email", "-e", help="email PayPal"),
    password: str = typer.Option("", "--password", "-p", help="password PayPal (kosong = ditanya)"),
    cc: str = typer.Option(..., "--cc", help="nomor kartu"),
    exp: str = typer.Option(..., "--exp", help="kedaluwarsa MM/YY"),
    cvv: str = typer.Option("", "--cvv", help="CVV (kosong = ditanya)"),
    headless: bool = typer.Option(False, "--headless/--headed", help="jalankan tanpa jendela browser"),
) -> None:
    """Tambah kartu ke satu akun: email → password → cc → exp → cvv."""
    settings = load_settings()
    if headless:
        settings = Settings(**{**settings.__dict__, "headless": True})
    new_run_id()
    setup_logging(settings)
    raise typer.Exit(run_manual(settings, email=email, password=password, cc=cc, exp=exp, cvv=cvv))


@app.command()
def tg_login(wait: bool = True, minutes: int = 10) -> None:
    """Login Telegram Web sekali (sesi disimpan di profil .profile).

    Jendela dibiarkan terbuka sampai kolom chat terdeteksi atau `minutes` habis.
    """
    from pathlib import Path

    from playwright.sync_api import sync_playwright

    profile = Path(__file__).resolve().parent / ".profile"
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(
            str(profile), headless=False, viewport={"width": 1366, "height": 850},
            locale="en-US", timezone_id="Asia/Jakarta",
            args=["--disable-blink-features=AutomationControlled", "--start-maximized",
                  "--remote-debugging-port=9222"],
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://web.telegram.org/k/", wait_until="load", timeout=90000)
        page.wait_for_timeout(6000)
        print("\n── Login Telegram Web ──")
        print("1. Klik 'LOG IN BY PHONE NUMBER', isi nomor (+62...), kirim.")
        print("2. Masukkan kode dari aplikasi Telegram.")
        print(f"3. Tunggu sampai daftar chat muncul (maks {minutes} menit).")
        if not wait:
            print("(mode tanpa tunggu — jendela dibiarkan terbuka)")
        ok = False
        for i in range(minutes * 6):
            page.wait_for_timeout(10000)
            state = page.evaluate(LOGGED_IN_JS)
            print(f"  t+{(i + 1) * 10}s | logged_in={state}")
            if state:
                print("Login terdeteksi, verifikasi stabilitas 30 detik…")
                page.wait_for_timeout(30000)
                if page.evaluate(LOGGED_IN_JS):
                    ok = True
                    break
        if ok:
            page.wait_for_timeout(5000)
            print("Sesi tersimpan di profil .profile.")
        else:
            print("Sesi belum aktif — ulangi bila perlu.")
        ctx.close()


@app.command()
def main(
    headless: bool = typer.Option(False, "--headless/--headed", help="jalankan tanpa jendela browser"),
    resume: bool = typer.Option(False, "--resume/--fresh", help="lanjutkan batch dari index terakhir"),
) -> None:
    settings = load_settings()
    if headless:
        settings = Settings(**{**settings.__dict__, "headless": True})
    new_run_id()
    setup_logging(settings)

    mode = ask_mode()
    if not mode:
        print("Mode tidak dipilih.")
        raise typer.Exit(2)

    if mode == "1":
        raise typer.Exit(run_manual(settings))
    raise typer.Exit(run_wordlist(settings, resume=resume))


if __name__ == "__main__":
    try:
        app()
    except KeyboardInterrupt:
        print("\nDibatalkan.")
        sys.exit(130)
