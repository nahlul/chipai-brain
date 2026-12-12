"""Step 3-6: deteksi halaman verifikasi, ambil OTP dari temp mail, submit, tunggu summary."""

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
    r"(?:code|kode|otp)[:\s]+([A-Z0-9]{4,8})\b",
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


def choose_option(page: Any) -> str:
    """Baca opsi verifikasi yang tersedia, pilih yang berlabel email/SMS."""
    text = body_text(page).lower()
    if "email" in text:
        kind = "email"
    elif "sms" in text or "text" in text or "telepon" in text:
        kind = "sms"
    else:
        kind = "unknown"
    for s in sel("verify_options"):
        try:
            loc = page.locator(s).first
            if not loc.count() or not loc.is_visible():
                continue
            label = (loc.inner_text() or "").lower()
            if kind == "email" and "email" in label:
                move_and_click(page, loc, "verify.option")
                page.wait_for_timeout(3000)
                return kind
            if kind == "sms" and ("sms" in label or "text" in label):
                move_and_click(page, loc, "verify.option")
                page.wait_for_timeout(3000)
                return kind
        except Exception:  # noqa: BLE001
            continue
    log("verify", f"opsi verifikasi terdeteksi: {kind} (tanpa klik)")
    return kind


def open_temp_mail(page: Any, address: str, url: str) -> None:
    page.goto(url, wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(2500)
    box = wait_any(
        page,
        ["input[placeholder*='@']", "input[type='email']", "input[type='text']"],
        15000,
    )
    if box is None:
        raise VerifyBlocked("input inbox temp mail tidak ditemukan")
    move_and_click(page, box, "tempmail.inbox")
    type_text(box, address, "tempmail.inbox")
    box.press("Enter")
    page.wait_for_timeout(2500)
    log("tempmail", f"inbox dibuka untuk {address}")


def poll_code(page: Any, timeout: int) -> str:
    """Refresh inbox sampai email PayPal berisi kode muncul, atau timeout."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            page.reload(wait_until="domcontentloaded", timeout=30000)
        except Exception:  # noqa: BLE001
            pass
        page.wait_for_timeout(random.uniform(2500, 4500))
        text = body_text(page)
        if "paypal" not in text.lower():
            continue
        code = extract_code(text)
        if code:
            log("tempmail", f"kode ditemukan: {code}")
            return code
    return ""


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
        if "/myaccount/summary" in page.url:
            return True
        if is_verify_page(page):
            page.wait_for_timeout(1500)
            continue
        page.wait_for_timeout(1500)
    return "/myaccount/summary" in page.url


def run(paypal: Any, tempmail: Any, temp_address: str, settings: Settings, run_id: str) -> str:
    """Kembalikan tipe opsi verifikasi yang dipakai. Raise VerifyBlocked bila gagal."""
    if not is_verify_page(paypal):
        log("verify", "tidak ada halaman verifikasi, lanjut")
        return "none"

    kind = choose_option(paypal)
    log("verify", f"menunggu OTP (tipe={kind}, timeout={settings.otp_timeout}s)")
    open_temp_mail(tempmail, temp_address, settings.temp_mail_url)

    code = poll_code(tempmail, settings.otp_timeout)
    if not code:
        shot(tempmail, run_id, "otp_timeout")
        raise VerifyBlocked("otp_timeout: kode tidak masuk sampai batas waktu")

    paypal.bring_to_front()
    submit_code(paypal, code)
    paypal.wait_for_timeout(6000)

    if not wait_summary(paypal):
        shot(paypal, run_id, "summary_timeout")
        if is_verify_page(paypal):
            raise VerifyBlocked("halaman verifikasi berulang setelah kode dikirim")
        raise VerifyBlocked(f"tidak sampai {PAYPAL_SUMMARY} (url={paypal.url})")
    log("verify", "login terverifikasi, sampai halaman akun")
    return kind
