"""Prompt tahan EOF (jalankan.bat Windows menutup stdin setelah pipe)."""

from __future__ import annotations

import getpass


def ask(label: str) -> str:
    try:
        return input(label).strip()
    except EOFError:
        return ""


def ask_secret(label: str) -> str:
    try:
        return getpass.getpass(label)
    except EOFError:
        return ""


def confirm(label: str = "Lanjut? (y/n): ") -> bool:
    return ask(label).lower() in ("y", "ya", "yes")
