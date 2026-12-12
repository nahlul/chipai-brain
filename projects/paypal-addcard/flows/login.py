"""Step 1-2: buka halaman signin, isi email, lanjut, isi password, submit."""

from __future__ import annotations

from typing import Any

from config import PAYPAL_SIGNIN
from core.humanize import human_pause, move_and_click, type_text
from core.logger import log
from flows.common import body_text, shot, wait_any


class LoginError(RuntimeError):
    pass


def open_signin(page: Any, run_id: str) -> None:
    log("login", f"buka {PAYPAL_SIGNIN}")
    page.goto(PAYPAL_SIGNIN, wait_until="domcontentloaded", timeout=70000)
    page.wait_for_timeout(4000)
    if wait_any(page, "signin_email", 25000) is None:
        shot(page, run_id, "signin_form_missing")
        raise LoginError(f"form email tidak muncul (url={page.url})")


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


def run(page: Any, email: str, password: str, run_id: str) -> None:
    open_signin(page, run_id)
    fill_email(page, email)
    fill_password(page, password)
