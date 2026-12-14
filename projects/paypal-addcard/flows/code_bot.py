"""Baca kode verifikasi dari bot Telegram @temptcode_bot lewat Telegram Web.

Alur: buka web.telegram.org (sesi tersimpan di TG_STATE), buka @temptcode_bot,
kirim email, tunggu balasan berisi kode, ambil kode terbaru.

Catatan selector: Telegram Web (versi K) memakai div ber-class `input-field-input`
(contenteditable) untuk kolom pesan, bukan <textarea>. Kode OTP diambil dari
elemen pesan terakhir yang cocok pola kode.
"""

from __future__ import annotations

import re
import time
from typing import Any

from config import TEMTCODE_URL
from core.logger import log
from flows.common import body_text, shot

CODE_RE = re.compile(r"\b(\d{6})\b")
MSG_SELECTOR = "div.bubble-content, div.message .text-content, div.message"


class BotError(RuntimeError):
    pass


def _click_js(page: Any, text: str) -> bool:
    return bool(
        page.evaluate(
            """(t) => { const b=[...document.querySelectorAll('button')]
                 .find(x=>x.innerText.includes(t)); if(!b) return false; b.click(); return true; }""",
            text,
        )
    )


def open_web(page: Any, run_id: str) -> None:
    log("bot", "buka Telegram Web")
    page.goto("https://web.telegram.org/k/", wait_until="load", timeout=90000)
    page.wait_for_timeout(12000)
    text = body_text(page).lower()
    if "log in by qr code" in text or "sign in to telegram" in text:
        shot(page, run_id, "tg_logged_out")
        raise BotError("sesi Telegram Web belum login (jalankan: python main.py tg-login)")


def open_bot(page: Any, run_id: str) -> None:
    log("bot", f"buka {TEMTCODE_URL}")
    page.goto(TEMTCODE_URL, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(6000)
    # halaman preview t.me punya tombol "START BOT" -> buka chat di Telegram Web
    if _click_js(page, "START BOT"):
        page.wait_for_timeout(8000)
    if page.locator("div.input-field-input").count() == 0:
        shot(page, run_id, "bot_chat_missing")
        raise BotError(f"chat bot tidak terbuka (url={page.url})")


def send(page: Any, text: str) -> None:
    box = page.locator("div.input-field-input").last
    box.click()
    page.keyboard.type(text, delay=60)
    page.keyboard.press("Enter")
    log("bot", f"kirim ke bot: {text}")
    page.wait_for_timeout(2000)


def _messages(page: Any) -> list[str]:
    try:
        return page.evaluate(
            """() => [...document.querySelectorAll('.bubble-content, .message .text-content')]
                 .map(e => e.innerText.trim()).filter(Boolean)"""
        )
    except Exception:  # noqa: BLE001
        return []


def wait_code(page: Any, run_id: str, timeout: int, sent_at: float) -> str:
    """Tunggu balasan bot berisi kode 6 digit yang muncul setelah `sent_at`."""
    deadline = time.time() + timeout
    seen: set[str] = set()
    while time.time() < deadline:
        for msg in reversed(_messages(page)):
            if msg in seen:
                continue
            seen.add(msg)
            match = CODE_RE.search(msg)
            if match:
                log("bot", f"kode diterima: {match.group(1)}")
                return match.group(1)
        page.wait_for_timeout(2500)
    shot(page, run_id, "bot_code_timeout")
    raise BotError(f"kode tidak masuk dalam {timeout}s")


def fetch_code(page: Any, email: str, run_id: str, timeout: int) -> str:
    open_web(page, run_id)
    open_bot(page, run_id)
    sent_at = time.time()
    send(page, email)
    return wait_code(page, run_id, timeout, sent_at)
