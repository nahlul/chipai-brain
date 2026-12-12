"""Klien API temp-mail ftstoresz (api-mail.ftstoresz.com).

Endpoint publik, tanpa auth. Semua fungsi mengembalikan data mentah dari API.
"""
from __future__ import annotations

import re
import time
from typing import Any

import httpx

API_BASE = "https://api-mail.ftstoresz.com"
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

# Kode OTP: 4-8 digit yang berdiri sendiri, atau kode alfanumerik gaya "ABC-123".
_DIGIT_CODE = re.compile(r"(?<![A-Za-z0-9])(\d{4,8})(?![A-Za-z0-9])")
_ALNUM_CODE = re.compile(r"(?<![A-Za-z0-9])([A-Z0-9]{2,6}-[A-Z0-9]{2,6})(?![A-Za-z0-9])")
_NOISE = re.compile(r"(?i)\b(20\d{2}|19\d{2})\b")

TAG_RE = re.compile(r"<[^>]+>")


def is_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value.strip()))


def strip_html(html: str) -> str:
    text = TAG_RE.sub(" ", html or "")
    return re.sub(r"\s+", " ", text).strip()


def extract_code(*parts: str) -> str | None:
    """Ambil kode verifikasi dari subject/body. Prioritas: baris berlabel kode."""
    text = "\n".join(p for p in parts if p)
    if not text.strip():
        return None

    # 1) Pola berlabel: "kode: 123456", "OTP 123456", "verification code is 123456"
    labelled = re.search(
        r"(?i)(?:kode|code|otp|pin|token|verifikasi|verification|sandi)"
        r"[^0-9A-Za-z]{0,20}([A-Z0-9]{2,6}-[A-Z0-9]{2,6}|\d{4,8})(?![0-9A-Za-z])",
        text,
    )
    if labelled:
        return labelled.group(1)

    # 2) Kode alfanumerik bergaya XXX-XXX
    alnum = _ALNUM_CODE.search(text)
    if alnum:
        return alnum.group(1)

    # 3) Digit berdiri sendiri, buang yang mirip tahun
    for match in _DIGIT_CODE.finditer(text):
        candidate = match.group(1)
        if _NOISE.fullmatch(candidate):
            continue
        return candidate
    return None


class TempMail:
    def __init__(self, base: str = API_BASE, timeout: float = 15.0) -> None:
        self._client = httpx.AsyncClient(
            base_url=base,
            timeout=timeout,
            headers={"accept": "application/json", "user-agent": "chipai-tempmail-bot/1.0"},
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def list_emails(self, address: str, limit: int = 20) -> list[dict[str, Any]]:
        resp = await self._client.get(f"/emails/{address}", params={"limit": limit})
        resp.raise_for_status()
        payload = resp.json()
        return payload.get("result") or []

    async def get_email(self, email_id: str) -> dict[str, Any]:
        resp = await self._client.get(f"/inbox/{email_id}")
        resp.raise_for_status()
        return resp.json().get("result") or {}

    async def delete_email(self, email_id: str) -> bool:
        resp = await self._client.delete(f"/inbox/{email_id}")
        return resp.is_success

    async def domains(self) -> list[str]:
        try:
            resp = await self._client.get("/domains")
            payload = resp.json()
        except Exception:
            return []
        result = payload.get("result")
        if isinstance(result, list):
            return [d for d in result if isinstance(d, str)]
        if isinstance(result, dict):
            return [d for d in result.get("supported_domains", []) if isinstance(d, str)]
        return []


def age_seconds(received_at: int | float | None) -> float:
    if not received_at:
        return 0.0
    return max(0.0, time.time() - float(received_at))
