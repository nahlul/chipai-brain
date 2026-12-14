"""Step 4-6: halaman verifikasi → pilih "Get an email" → ambil kode dari bot → submit → beranda.

Bot pembaca kode (@temptcode_bot) dibuka di tab B. Alur:
1. deteksi halaman "Choose how to continue"
2. klik opsi email (label "Get an email" / "Dapatkan email")
3. kirim email akun ke bot, tunggu kode terbit di chat
4. salin kode, paste ke kolom OTP PayPal, submit
5. tunggu sampai halaman akun (summary/beranda)
"""

from __future__ import annotations

import random
import re
import time
from typing import Any

from config import PAYPAL_SUMMARY, Settings
from core.humanize import move_and_click, type_text
from core.logger import log
from flows.common import body_text, has_marker, sel, shot, wait_any

CODE_PATTERNS = (
    r"\b(\d{6})\b",
    r"\b(\d{4}\s?\d{2})\b",
    r"(?:code|kode|otp)\s*(?:is|adalah|:|-)\s*([A-Z0-9]{4,8})\b",
    r"(?:code|kode|otp)\b[^.]{0,40}?\b(\d{4,8})\b",
)

# label opsi "Get an email" dalam berbagai bahasa
EMAIL_OPTION_LABELS = (
    "get an email",
    "get a code",
    "email me",
    "dapatkan email",
    "kirim email",
    "email",
)

# penanda halaman pemilihan metode verifikasi
CHOOSE_MARKERS = (
    "choose how to continue",
    "how do you want to get your code",
    "pilih cara melanjutkan",
    "pilih cara",
    "get an email",
    "dapatkan email",
)


class VerifyBlocked(RuntimeError):
    """Verifikasi tidak bisa dilewati."""


def extract_code(text: str) -> str:
    flat = re.sub(r"<[^>]+>", " ", text or "")
    flat = re.sub(r"\s+", " ", flat)
    for pat in CODE_PATTERNS:
        m = re.search(pat, flat, re.I)
        if m:
            return m.group(1).replace(" ", "")
    return ""


def is_verify_page(page: Any) -> bool:
    if wait_any(page, "otp_input", 1200) is not None:
        return True
    return has_marker(body_text(page), "verify_markers")


def is_choose_page(page: Any) -> bool:
    low = body_text(page).lower()
    return any(m in low for m in CHOOSE_MARKERS)


def choose_email_option(page: Any, run_id: str) -> bool:
    """Pilih opsi "Get an email" di halaman Choose how to continue."""
    for _ in range(3):
        for s in sel("verify_email_option"):
            try:
                loc = page.locator(s).first
                if not loc.count() or not loc.is_visible():
                    continue
                move_and_click(page, loc, "verify.email_option")
                page.wait_for_timeout(3000)
                log("verify", "opsi 'Get an email' dipilih")
                return True
            except Exception:  # noqa: BLE001
                continue
        # fallback: cari teks apa pun yang memuat label email
        for label in EMAIL_OPTION_LABELS:
            try:
                loc = page.get_by_text(label, exact=False).first
                if loc.count() and loc.is_visible():
                    move_and_click(page, loc, "verify.email_option")
                    page.wait_for_timeout(3000)
                    log("verify", f"opsi email dipilih via teks '{label}'")
                    return True
            except Exception:  # noqa: BLE001
                continue
        page.wait_for_timeout(2000)
    shot(page, run_id, "email_option_missing")
    return False


# ------------------------------------------------------------------ bot kode


def open_code_bot(bot_page: Any, run_id: str) -> None:
    """Pastikan chat bot pembaca kode terbuka dan siap diketik.

    t.me/<bot> menampilkan halaman preview; tombol "START BOT" membuka chat
    di Telegram Web. Bila sesi belum login, halaman tetap preview tanpa kolom
    pesan — kasus itu dilaporkan sebagai VerifyBlocked.
    """
    from config import TEMTCODE_URL

    try:
        if "temptcode" not in (bot_page.url or ""):
            bot_page.goto(TEMTCODE_URL, wait_until="domcontentloaded", timeout=60000)
            bot_page.wait_for_timeout(4000)
        if bot_page.locator("div.input-field-input").count() == 0:
            clicked = bot_page.evaluate(
                """() => { const b=[...document.querySelectorAll('a,button')]
                     .find(x=>x.innerText.includes('START BOT')); if(!b) return false; b.click(); return true; }"""
            )
            if clicked:
                bot_page.wait_for_timeout(8000)
        if bot_page.locator("div.input-field-input").count() == 0:
            shot(bot_page, run_id, "code_bot_logged_out")
            raise VerifyBlocked("Telegram Web belum login (jalankan: python main.py tg-login)")
        bot_page.bring_to_front()
    except VerifyBlocked:
        raise
    except Exception as exc:  # noqa: BLE001
        log("verify", f"gagal membuka bot pembaca kode: {exc}", status="warn")
        shot(bot_page, run_id, "code_bot_missing")


def _chat_input(bot_page: Any) -> Any | None:
    return wait_any(bot_page, "tg_input", 25000)


def ask_code_via_bot(bot_page: Any, email: str, run_id: str) -> None:
    """Kirim alamat email ke bot supaya kode OTP terbit di chat."""
    box = _chat_input(bot_page)
    if box is None:
        shot(bot_page, run_id, "code_bot_input_missing")
        raise VerifyBlocked("kolom chat bot pembaca kode tidak ditemukan")
    move_and_click(bot_page, box, "codebot.input")
    type_text(box, email, "codebot.input")
    box.press("Enter")
    log("verify", f"email dikirim ke bot pembaca kode: {email}")
    bot_page.wait_for_timeout(2500)


def _chat_text(bot_page: Any) -> str:
    """Ambil teks pesan terakhir di chat (bukan seluruh halaman)."""
    for s in sel("tg_messages"):
        try:
            loc = bot_page.locator(s).last
            if loc.count():
                return loc.inner_text(timeout=4000) or ""
        except Exception:  # noqa: BLE001
            continue
    return body_text(bot_page)


def poll_code_from_bot(bot_page: Any, timeout: int) -> str:
    """Tunggu kode OTP muncul di chat bot, atau timeout."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        text = _chat_text(bot_page)
        code = extract_code(text)
        if code:
            log("verify", f"kode diterima dari bot: {code}")
            return code
        bot_page.wait_for_timeout(random.uniform(2000, 3500))
    return ""


# ------------------------------------------------------------------ submit


def submit_code(page: Any, code: str) -> None:
    box = wait_any(page, "otp_input", 20000)
    if box is None:
        raise VerifyBlocked("kolom kode tidak muncul")
    move_and_click(page, box, "verify.otp")
    type_text(box, code, "verify.otp")
    btn = wait_any(page, "otp_submit", 8000)
    if btn is not None:
        move_and_click(page, btn, "verify.submit")
    else:
        box.press("Enter")
    log("verify", "kode dikirim")


def wait_summary(page: Any, timeout: int = 90) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if "/myaccount/summary" in page.url or "/myaccount/home" in page.url:
            return True
        if is_verify_page(page):
            page.wait_for_timeout(1500)
            continue
        page.wait_for_timeout(1500)
    return "/myaccount/summary" in page.url or "/myaccount/home" in page.url


def run(paypal: Any, code_bot: Any, email: str, settings: Settings, run_id: str) -> str:
    """Kembalikan tipe opsi verifikasi yang dipakai. Raise VerifyBlocked bila gagal."""
    if not is_verify_page(paypal) and not is_choose_page(paypal):
        log("verify", "tidak ada halaman verifikasi, lanjut")
        return "none"

    if is_choose_page(paypal):
        if not choose_email_option(paypal, run_id):
            raise VerifyBlocked("opsi 'Get an email' tidak ditemukan")
    else:
        log("verify", "halaman verifikasi langsung (tanpa pilihan metode)")

    log("verify", f"menunggu OTP dari bot (timeout={settings.bot_otp_timeout}s)")
    open_code_bot(code_bot, run_id)
    ask_code_via_bot(code_bot, email, run_id)

    code = poll_code_from_bot(code_bot, settings.bot_otp_timeout)
    if not code:
        shot(code_bot, run_id, "otp_timeout")
        raise VerifyBlocked("otp_timeout: kode tidak terbit di bot sampai batas waktu")

    paypal.bring_to_front()
    submit_code(paypal, code)
    paypal.wait_for_timeout(6000)

    if not wait_summary(paypal):
        shot(paypal, run_id, "summary_timeout")
        if is_verify_page(paypal):
            raise VerifyBlocked("halaman verifikasi berulang setelah kode dikirim")
        raise VerifyBlocked(f"tidak sampai halaman akun (url={paypal.url})")
    log("verify", f"login terverifikasi, sampai halaman akun ({PAYPAL_SUMMARY})")
    return "email"
