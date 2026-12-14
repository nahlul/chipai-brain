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
def tg_login() -> None:
    """Login Telegram Web sekali (sesi disimpan di profil .profile)."""
    from core import browser

    pw, browser_obj = browser.launch(headless=False)
    ctx = browser_obj.new_context()
    page = ctx.new_page()
    page.goto("https://web.telegram.org/k/", wait_until="load", timeout=90000)
    page.wait_for_timeout(8000)
    print("\n── Login Telegram Web ──")
    print("1. Di jendela browser: klik 'LOG IN BY PHONE NUMBER'.")
    print("2. Isi nomor (+62...), kirim, lalu masukkan kode dari aplikasi Telegram.")
    print("3. Tunggu sampai daftar chat muncul.")
    prompt.ask("Tekan Enter di sini setelah chat Telegram terbuka… ")
    page.wait_for_timeout(3000)
    ok = page.locator("div.input-field-input").count() > 0
    print("Sesi tersimpan di profil .profile." if ok else "Sesi belum aktif — ulangi bila perlu.")
    ctx.close()
    browser_obj.close()
    pw.stop()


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
