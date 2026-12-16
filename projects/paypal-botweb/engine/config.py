"""Konfigurasi terpusat dari .env (python-dotenv)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent          # engine/
PROJECT_ROOT = ROOT.parent                      # paypal-botweb/
DATA_DIR = ROOT / "data"
INPUTS_DIR = ROOT / "inputs"
LOGS_DIR = PROJECT_ROOT / "logs"
SHOTS_DIR = PROJECT_ROOT / "screenshots"

for _d in (DATA_DIR, INPUTS_DIR, LOGS_DIR, SHOTS_DIR):
    _d.mkdir(exist_ok=True)

load_dotenv(PROJECT_ROOT / ".env")


def _bool(key: str, default: bool = False) -> bool:
    raw = os.getenv(key)
    if raw is None or raw.strip() == "":
        return default
    return raw.strip().lower() in ("1", "true", "yes", "y", "on")


def _int(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, "").strip() or default)
    except ValueError:
        return default


def _float(key: str, default: float) -> float:
    try:
        return float(os.getenv(key, "").strip() or default)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    telegram_bot_token: str
    telegram_chat_id: str
    headless: bool
    otp_timeout: int
    account_delay_min: float
    account_delay_max: float
    log_level: str
    temp_mail_url: str
    max_attempts: int
    retry_backoff: float
    shot_limit: int
    # --- bot Telegram (mode /add) ---
    bot_token: str
    bot_admin_ids: tuple[int, ...]
    bot_public: bool
    bot_otp_timeout: int
    bot_job_timeout: int
    bot_queue_max: int
    bot_browser_slots: int
    telegram_web_url: str
    tg_state: str

    @property
    def telegram_enabled(self) -> bool:
        return bool(self.telegram_bot_token and self.telegram_chat_id)

    @property
    def bot_enabled(self) -> bool:
        return bool(self.bot_token)


def _ids(raw: str) -> tuple[int, ...]:
    out = []
    for part in (raw or "").replace(";", ",").split(","):
        part = part.strip()
        if part.lstrip("-").isdigit():
            out.append(int(part))
    return tuple(out)


def load_settings() -> Settings:
    lo = _float("ACCOUNT_DELAY_MIN", 20.0)
    hi = _float("ACCOUNT_DELAY_MAX", 45.0)
    if hi < lo:
        lo, hi = hi, lo
    return Settings(
        telegram_bot_token=os.getenv("TELEGRAM_BOT_TOKEN", "").strip(),
        telegram_chat_id=os.getenv("TELEGRAM_CHAT_ID", "").strip(),
        headless=_bool("HEADLESS", False),
        otp_timeout=_int("OTP_TIMEOUT", 180),
        account_delay_min=lo,
        account_delay_max=hi,
        log_level=os.getenv("LOG_LEVEL", "INFO").strip().upper() or "INFO",
        temp_mail_url=os.getenv("TEMP_MAIL_URL", "https://temp.ftstoresz.com/").strip(),
        max_attempts=_int("MAX_ATTEMPTS", 3),
        retry_backoff=_float("RETRY_BACKOFF", 2.0),
        shot_limit=_int("SHOT_LIMIT", 10),
        bot_token=os.getenv("BOT_TOKEN", "").strip(),
        bot_admin_ids=_ids(os.getenv("BOT_ADMIN_IDS", "")),
        bot_public=_bool("BOT_PUBLIC", False),
        bot_otp_timeout=_int("BOT_OTP_TIMEOUT", 180),
        bot_job_timeout=_int("BOT_JOB_TIMEOUT", 600),
        bot_queue_max=_int("BOT_QUEUE_MAX", 20),
        bot_browser_slots=_int("BOT_BROWSER_SLOTS", 2),
        telegram_web_url=os.getenv("TELEGRAM_WEB_URL", "https://web.telegram.org/k/").strip(),
        tg_state=os.getenv("TG_STATE", ".profile/tg_state.json").strip(),
    )


PAYPAL_SIGNIN = "https://www.paypal.com/id/signin"
PAYPAL_SUMMARY = "https://www.paypal.com/myaccount/summary"
PAYPAL_ADD_CARD = "https://www.paypal.com/myaccount/money/cards/new/embeddable/manual"

# Bot pembaca kode OTP (dipakai manual oleh user, bukan API)
TEMTCODE_BOT = "temptcode_bot"
TEMTCODE_URL = "https://t.me/temptcode_bot"
