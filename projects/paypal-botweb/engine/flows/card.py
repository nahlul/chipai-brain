"""Step 7-10: dari beranda → menu Kartu → tombol tambah kartu → isi CC/exp/cvv → submit.

Navigasi lewat UI (bukan URL langsung) sesuai alur kerja manual. Kalau menu tidak
ketemu, fallback ke URL form kartu supaya run tidak mati.
"""

from __future__ import annotations

import time
from typing import Any

from config import PAYPAL_ADD_CARD, PAYPAL_SUMMARY
from core.humanize import light_scroll, move_and_click, type_text
from core.logger import log
from flows import address
from flows.common import body_text, classify, shot, wait_any


class CardError(RuntimeError):
    pass


def open_form(page: Any, run_id: str) -> None:
    """Form kartu harus sudah terbuka di halaman ini."""
    if wait_any(page, "card_number", 25000) is None:
        shot(page, run_id, "card_form_missing")
        raise CardError(f"form kartu tidak muncul (url={page.url})")


def goto_home(page: Any, run_id: str) -> None:
    log("card", "kembali ke beranda akun")
    if "/myaccount/summary" not in page.url and "/myaccount/home" not in page.url:
        page.goto(PAYPAL_SUMMARY, wait_until="domcontentloaded", timeout=70000)
    page.wait_for_timeout(4000)
    if wait_any(page, "nav_cards", 20000) is None:
        log("card", "menu kartu tidak terlihat di beranda", status="warn")
        shot(page, run_id, "home_nav_missing")


def open_cards_menu(page: Any, run_id: str) -> None:
    """Klik menu Kartu/Wallet di beranda."""
    nav = wait_any(page, "nav_cards", 20000)
    if nav is None:
        shot(page, run_id, "cards_menu_missing")
        raise CardError("menu Kartu tidak ditemukan di beranda")
    move_and_click(page, nav, "card.menu")
    page.wait_for_timeout(4000)
    log("card", f"menu kartu dibuka (url={page.url})")


def click_add_card(page: Any, run_id: str) -> bool:
    """Klik tombol tambah/tautkan kartu di halaman kartu."""
    for _ in range(3):
        btn = wait_any(page, "add_card_button", 8000)
        if btn is not None:
            move_and_click(page, btn, "card.add")
            page.wait_for_timeout(4000)
            log("card", "tombol tambah kartu ditekan")
            return True
        page.wait_for_timeout(2000)
    shot(page, run_id, "add_card_button_missing")
    return False


def open_via_menu(page: Any, run_id: str) -> None:
    """Beranda → Kartu → Tambah kartu. Fallback ke URL form kalau gagal."""
    goto_home(page, run_id)
    try:
        open_cards_menu(page, run_id)
        if click_add_card(page, run_id) and wait_any(page, "card_number", 15000) is not None:
            return
        log("card", "form tidak terbuka dari menu, fallback URL", status="warn")
    except CardError as exc:
        log("card", f"{exc} — fallback URL", status="warn")
    page.goto(PAYPAL_ADD_CARD, wait_until="domcontentloaded", timeout=70000)
    page.wait_for_timeout(5000)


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
    open_via_menu(page, run_id)
    open_form(page, run_id)
    fill_card(page, card["number"], card["exp"], card["cvv"], card.get("holder", ""))
    address.run(page)
    return submit(page, run_id)
