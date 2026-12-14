"""Test validasi input, wordlist, dan format pesan Telegram."""

from __future__ import annotations

from pathlib import Path

import pytest

from config import Settings
from core import telegram
from runner import load_accounts, load_cards, luhn_ok, normalize_exp, validate_account, validate_card

FIX = Path(__file__).parent / "fixtures"


def test_luhn():
    assert luhn_ok("4111111111111111") is True
    assert luhn_ok("4111111111111112") is False
    assert luhn_ok("123") is False


def test_normalize_exp():
    assert normalize_exp("12/29") == "12/29"
    assert normalize_exp("1/2030") == "01/30"
    assert normalize_exp("1229") == "12/29"
    with pytest.raises(ValueError):
        normalize_exp("13/29")
    with pytest.raises(ValueError):
        normalize_exp("01/20")


def test_validate_account():
    assert validate_account(" a@b.co ", "rahasia").email == "a@b.co"
    with pytest.raises(ValueError):
        validate_account("bukan-email", "rahasia")
    with pytest.raises(ValueError):
        validate_account("a@b.co", "123")


def test_validate_card():
    c = validate_card("4111 1111 1111 1111", "12/29", "123", " NAMA ")
    assert c.number == "4111111111111111" and c.holder == "NAMA"
    with pytest.raises(ValueError):
        validate_card("4111111111111111", "12/29", "12")


def test_wordlist_parsing(tmp_path):
    acc = tmp_path / "accounts.txt"
    acc.write_text("# komentar\nsatu@mail.com:pw123456\nbaris-rusak\ndua@mail.com:pw123456\n")
    assert [a.email for a in load_accounts(acc)] == ["satu@mail.com", "dua@mail.com"]

    cards = tmp_path / "cards.txt"
    cards.write_text("4111111111111111|12/29|123|NAMA\n5555555555554444|09/28|456\nrusak\n")
    got = load_cards(cards)
    assert len(got) == 2 and got[0].holder == "NAMA"


def test_telegram_message_three_blocks():
    s = Settings(
        "t", "c", True, 10, 1, 2, "INFO", "u", 3, 1.0, 5,
        "bt", (), False, 60, 300, 5, 1, "https://web.telegram.org/k/", ".profile/tg_state.json",
    )
    results = [
        {"email": "a@b.co", "card_last4": "1111", "status": "SUCCESS", "step": "card", "reason": "ok"},
        {"email": "c@d.co", "card_last4": "2222", "status": "VERIFY_BLOCKED", "step": "verify", "reason": "otp_timeout"},
        {"email": "e@f.co", "card_last4": "3333", "status": "FAILED", "step": "login", "reason": "password salah"},
    ]
    msg = telegram.build_message(results, "run1")
    assert "BERHASIL</b> (1)" in msg and "TERTAHAN VERIFIKASI</b> (1)" in msg and "GAGAL</b> (1)" in msg
    assert msg.index("BERHASIL") < msg.index("TERTAHAN") < msg.index("GAGAL")
    assert s.telegram_enabled is True
