"""Pengiriman status ke Telegram: tiga blok terpisah, screenshot untuk yang gagal."""

from __future__ import annotations

import html
from pathlib import Path

import httpx

from config import Settings
from core.logger import log

API = "https://api.telegram.org/bot{token}/{method}"

CATEGORIES = (
    ("SUCCESS", "✅ BERHASIL"),
    ("VERIFY_BLOCKED", "⚠️ TERTAHAN VERIFIKASI"),
    ("FAILED", "❌ GAGAL"),
)


def _esc(text: str) -> str:
    return html.escape(str(text or "-"), quote=False)


def build_message(results: list[dict], run_id: str) -> str:
    lines = [f"<b>PayPal Add Card</b> — run <code>{_esc(run_id)}</code>"]
    total = len(results)
    ok = sum(1 for r in results if r["status"] == "SUCCESS")
    lines.append(f"Total {total} | berhasil {ok} | sisa {total - ok}")
    for status, title in CATEGORIES:
        rows = [r for r in results if r["status"] == status]
        lines.append("")
        lines.append(f"<b>{title}</b> ({len(rows)})")
        if not rows:
            lines.append("—")
            continue
        for r in rows:
            lines.append(
                f"• <code>{_esc(r['email'])}</code> | ****{_esc(r.get('card_last4', '----'))} "
                f"| step {_esc(r.get('step', '-'))} | {_esc(r.get('reason', '-'))}"
            )
    return "\n".join(lines)


def send_message(settings: Settings, text: str) -> bool:
    if not settings.telegram_enabled:
        log("telegram", "token/chat_id kosong, kirim dilewati", status="warn")
        return False
    url = API.format(token=settings.telegram_bot_token, method="sendMessage")
    try:
        r = httpx.post(
            url,
            data={
                "chat_id": settings.telegram_chat_id,
                "text": text[:4000],
                "parse_mode": "HTML",
                "disable_web_page_preview": "true",
            },
            timeout=25,
        )
        log("telegram", f"sendMessage HTTP {r.status_code}")
        return r.status_code == 200
    except Exception as exc:  # noqa: BLE001
        log("telegram", f"gagal kirim: {exc}", status="warn")
        return False


def send_photo(settings: Settings, path: Path, caption: str = "") -> bool:
    if not settings.telegram_enabled or not path.exists():
        return False
    url = API.format(token=settings.telegram_bot_token, method="sendDocument")
    try:
        with path.open("rb") as fh:
            r = httpx.post(
                url,
                data={"chat_id": settings.telegram_chat_id, "caption": caption[:900]},
                files={"document": (path.name, fh, "image/png")},
                timeout=60,
            )
        return r.status_code == 200
    except Exception as exc:  # noqa: BLE001
        log("telegram", f"gagal kirim screenshot: {exc}", status="warn")
        return False


def report(settings: Settings, results: list[dict], run_id: str) -> None:
    """Kirim ringkasan + screenshot untuk kategori gagal/tertahan (maks shot_limit)."""
    if not settings.telegram_enabled:
        log("telegram", "notifikasi dimatikan", status="warn")
        return
    send_message(settings, build_message(results, run_id))
    sent = 0
    for r in results:
        if sent >= settings.shot_limit:
            break
        if r["status"] in ("FAILED", "VERIFY_BLOCKED") and r.get("screenshot"):
            cap = f"{r['status']} — {r['email']} — {r.get('reason', '')}"
            if send_photo(settings, Path(r["screenshot"]), cap):
                sent += 1
