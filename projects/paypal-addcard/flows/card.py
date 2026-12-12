"""Step 7-9: buka form kartu, isi CC/exp/cvv + alamat, submit, klasifikasi."""

from __future__ import annotations

import time
from typing import Any

from config import PAYPAL_ADD_CARD
from core.humanize import light_scroll, move_and_click, type_text
from core.logger import log
from flows import address
from flows.common import body_text, classify, shot, wait_any


class CardError(RuntimeError):
    pass


def open_form(page: Any, run_id: str) -> None:
    log("card", f"buka {PAYPAL_ADD_CARD}")
    page.goto(PAYPAL_ADD_CARD, wait_until="domcontentloaded", timeout=70000)
    page.wait_for_timeout(5000)
    if wait_any(page, "card_number", 25000) is None:
        shot(page, run_id, "card_form_missing")
        raise CardError(f"form kartu tidak muncul (url={page.url})")


def _fill(page: Any, key: str, value: str, label: str) -> bool:
    loc = wait_any(page, key, 12000)
    if loc is None:
        log("card", f"field {label} tidak ditemukan", status="warn")
        return False
    move_and_click(page, loc, f"card.{label}")
    loc.fill("")
    type_text(loc, value, f"card.{label}")
    return True


def fill_card(page: Any, number: str, exp: str, cvv: str, holder: str = "") -> None:
    if not _fill(page, "card_number", number, "number"):
        raise CardError("field nomor kartu tidak ada")
    _fill(page, "card_exp", exp, "exp")
    _fill(page, "card_cvv", cvv, "cvv")
    if holder:
        _fill(page, "card_name", holder, "name")


def submit(page: Any, run_id: str) -> tuple[str, str]:
    light_scroll(page)
    btn = wait_any(page, "card_submit", 10000)
    if btn is None:
        shot(page, run_id, "card_submit_missing")
        raise CardError("tombol simpan kartu tidak ditemukan")
    move_and_click(page, btn, "card.submit")
    log("card", "tombol simpan ditekan")

    deadline = time.time() + 45
    while time.time() < deadline:
        page.wait_for_timeout(2500)
        status, reason = classify(body_text(page))
        if status != "FAILED" or "tidak ada penanda" not in reason:
            shot(page, run_id, f"result_{status.lower()}")
            return status, reason
    shot(page, run_id, "result_unknown")
    return "FAILED", "tidak ada penanda status setelah submit"


def run(page: Any, card: dict, run_id: str) -> tuple[str, str]:
    open_form(page, run_id)
    fill_card(page, card["number"], card["exp"], card["cvv"], card.get("holder", ""))
    address.run(page)
    return submit(page, run_id)
