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
