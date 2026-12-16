"""Step 1-3: buka PayPal + bot @temptcode_bot, isi email, lanjut, isi password, submit.

Urutan sesuai alur kerja: PayPal dibuka lebih dulu (tab A), bot pembaca kode
dibuka di tab B, baru kredensial diketik di tab A.
"""

from __future__ import annotations

from typing import Any

from config import PAYPAL_SIGNIN, TEMTCODE_URL
from core.humanize import human_pause, move_and_click, type_text
from core.logger import log
from flows.common import body_text, shot, wait_any


class LoginError(RuntimeError):
    pass


def open_signin(page: Any, run_id: str) -> None:
    log("login", f"buka {PAYPAL_SIGNIN}")
    page.goto(PAYPAL_SIGNIN, wait_until="domcontentloaded", timeout=70000)
    page.wait_for_timeout(4000)
    # DataDome kadang menahan halaman di iframe captcha ("Anda telah diblokir").
    for attempt in range(3):
        if wait_any(page, "signin_email", 8000) is not None:
            return
        if not _captcha_blocked(page):
            break
        log("login", f"captcha DataDome menahan halaman, muat ulang ({attempt + 1}/3)", status="warn")
        shot(page, run_id, f"captcha_block_{attempt + 1}")
        page.reload(wait_until="domcontentloaded", timeout=70000)
        page.wait_for_timeout(5000)
    if wait_any(page, "signin_email", 25000) is None:
        shot(page, run_id, "signin_form_missing")
        raise LoginError(f"form email tidak muncul (url={page.url})")


def _captcha_blocked(page: Any) -> bool:
    for frame in page.frames:
        if "captcha" not in frame.url:
            continue
        try:
            text = frame.inner_text("body", timeout=3000).lower()
        except Exception:  # noqa: BLE001
            continue
        if "diblokir" in text or "blocked" in text or "tidak dapat memuat" in text:
            return True
    return False


def open_code_bot(bot_page: Any, run_id: str) -> None:
    """Buka @temptcode_bot supaya siap menerima email sebelum kode diminta."""
    log("login", f"buka bot pembaca kode: {TEMTCODE_URL}")
    try:
        bot_page.goto(TEMTCODE_URL, wait_until="domcontentloaded", timeout=60000)
        bot_page.wait_for_timeout(3500)
    except Exception as exc:  # noqa: BLE001
        log("login", f"gagal buka bot pembaca kode: {exc}", status="warn")
        shot(bot_page, run_id, "code_bot_missing")


def fill_email(page: Any, email: str) -> None:
    box = wait_any(page, "signin_email", 20000)
    if box is None:
        raise LoginError("input email hilang")
    move_and_click(page, box, "login.email")
    type_text(box, email, "login.email")
    nxt = wait_any(page, "signin_next", 8000)
    if nxt is not None:
        move_and_click(page, nxt, "login.next")
    else:
        box.press("Enter")
    page.wait_for_timeout(3500)
    human_pause()


def fill_password(page: Any, password: str) -> None:
    box = wait_any(page, "signin_password", 25000)
    if box is None:
        err = body_text(page)[:200].replace("\n", " | ")
        raise LoginError(f"halaman password tidak muncul: {err}")
    move_and_click(page, box, "login.password")
    type_text(box, password, "login.password")
    btn = wait_any(page, "signin_login", 8000)
    if btn is not None:
        move_and_click(page, btn, "login.submit")
    else:
        box.press("Enter")
    log("login", "kredensial dikirim")
    page.wait_for_timeout(6000)


def run(page: Any, email: str, password: str, run_id: str, code_bot: Any = None) -> None:
    open_signin(page, run_id)
    if code_bot is not None:
        open_code_bot(code_bot, run_id)
    fill_email(page, email)
    fill_password(page, password)
