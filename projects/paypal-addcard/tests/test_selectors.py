"""Test selector terhadap fixture HTML nyata (patchright, headless)."""

from __future__ import annotations

from pathlib import Path

import pytest
from patchright.sync_api import sync_playwright

from flows import card, login, verify
from flows.common import body_text, classify, wait_any

FIX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def page():
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context()
        pg = ctx.new_page()
        yield pg
        ctx.close()
        b.close()


def _open(page, name: str) -> None:
    page.goto((FIX / name).as_uri())
    page.wait_for_load_state("load")
    page.wait_for_timeout(300)


def test_login_selectors(page):
    _open(page, "signin.html")
    assert wait_any(page, "signin_email", 3000) is not None
    assert wait_any(page, "signin_password", 3000) is not None
    assert wait_any(page, "signin_next", 3000) is not None
    assert wait_any(page, "signin_login", 3000) is not None
    login.fill_email(page, "uji@contoh.com")
    assert page.input_value("#email") == "uji@contoh.com"


def test_verify_page_detected_and_code_extracted(page):
    _open(page, "verify.html")
    assert verify.is_verify_page(page) is True
    assert wait_any(page, "otp_input", 3000) is not None
    assert verify.extract_code(body_text(page)) == "481920"
    assert verify.extract_code("Kode keamanan Anda 481920, berlaku 10 menit") == "481920"
    assert verify.extract_code("<p>Enter code <b>204871</b></p>") == "204871"


def test_choose_email_option_prefers_email(page):
    _open(page, "verify.html")
    assert verify.choose_email_option(page, "uji") is True


def test_card_fields_and_address(page):
    _open(page, "card.html")
    card.fill_card(page, "4111111111111111", "12/29", "123", "NAMA UJI")
    assert page.input_value("#cardnumber") == "4111111111111111"
    assert page.input_value("#cardExpiry") == "12/29"
    assert page.input_value("#cardCvv") == "123"
    assert page.input_value("#cardholderName") == "NAMA UJI"
    from flows import address

    data = address.run(page)
    assert page.input_value("#billingLine1") == data["address1"]
    assert page.input_value("#billingPostalCode") == data["zip"]
    if data["filled"]["state"]:
        assert page.input_value("#billingState") == data["state"]
    assert page.input_value("#billingPhone").startswith("08")


def test_tempmail_inbox_and_code(page):
    _open(page, "tempmail.html")
    assert verify.extract_code(body_text(page)) == "481920"


def test_classify_markers():
    assert classify("Your card has been added to your wallet.")[0] == "SUCCESS"
    assert classify("We need more information. Confirm your card.")[0] == "VERIFY_BLOCKED"
    assert classify("Sorry, that card was declined by the issuer.")[0] == "FAILED"
    assert classify("")[0] == "FAILED"


def test_code_bot_flow_types_email_and_reads_code(page):
    """Alur bot pembaca kode: kirim email ke chat, tunggu kode, paste ke OTP PayPal."""
    _open(page, "codebot.html")
    verify.ask_code_via_bot(page, "akun@mail.com", "uji")
    assert "akun@mail.com" in body_text(page)
    code = verify.poll_code_from_bot(page, timeout=10)
    assert code == "481920"

    _open(page, "verify.html")
    verify.submit_code(page, code)
    assert page.input_value("#otpCode") == "481920"


def test_choose_page_detected(page):
    _open(page, "verify.html")
    assert verify.is_choose_page(page) is True
