"""Klien API temp-mail ftstoresz (api-mail.ftstoresz.com) + ekstraksi kode OTP.

Endpoint publik, tanpa auth. Semua fungsi mengembalikan data mentah dari API.

Strategi ekstraksi: presisi dulu, baru fallback.
Prioritas utama: token yang paling dekat dengan label ("your verification code
is ..."), bukan kandidat terpanjang. Teks non-konten (style/script/head/komentar
HTML) dibuang lebih dulu supaya angka CSS tidak pernah ikut dinilai.
"""
from __future__ import annotations

import re
import time
from html import unescape as html_unescape
from typing import Any

import httpx

API_BASE = "https://api-mail.ftstoresz.com"
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")

# ---------------------------------------------------------------- token kode --
# Bentuk yang diterima: 4-8 digit (boleh dipisah spasi "847 291") atau ABC-123.
_TOKEN_PAT = r"(?:[A-Z]{2,6}[-–]\d{2,8}|\d(?:[ \u00a0]?\d){3,7})"
_TOKEN_RE = re.compile(r"(?<![A-Za-z0-9])(" + _TOKEN_PAT + r")(?![A-Za-z0-9])")
# Fallback terakhir: alfanumerik gabungan (XXXX-YYYY).
_ALNUM_RE = re.compile(r"(?<![A-Za-z0-9])([A-Z0-9]{2,6}-[A-Z0-9]{2,6})(?![A-Za-z0-9])")

# Kata yang bukan kode walau bentuknya mirip.
_STOPWORD = re.compile(
    r"(?i)^(?:the|your|this|that|here|below|adalah|kode|code|otp|pin|token|"
    r"expires?|berlaku|valid|minutes?|menit|seconds?|detik|hours?|jam)$"
)
# Angka 4 digit yang hampir pasti tahun, bukan OTP.
_YEAR = re.compile(r"^(?:19|20)\d{2}$")

# ---------------------------------------------------------------- label OTP --
_LABEL_RE = re.compile(
    r"""(?ix)
    (?: your \s+ | the \s+ )?
    (?:
        verification | confirmation | confirm | security | login | sign[-\s]?in
        | access | activation | recovery | one[-\s]?time | two[-\s]?factor
        | email \s+ code | auth(?:entication)? \s+ code
    )
    \s* [-\s] \s*
    (?: code | pin | password | passcode | token )
  | \botp\b
  | \bpasscode\b
  | \btwo[-\s]?factor \s+ code\b
  | kode \s* (?:verifikasi|otp|keamanan|masuk|aktivasi|rahasia)
    """
)

# Isi celah antara label dan token yang masih sah: spasi, tanda baca, atau
# kata sambung pendek. Kalau ada teks lain di celah, token itu BUKAN kode label.
_GAP_RE = re.compile(
    r"""(?ix)
    (?: \s
      | [:：\-\u2013\u2014>».,;=()\[\]"'*/\\|_~+!?&@#%$]
      | \b(?:is|are|was|ialah|adalah|yaitu|berikut|kamu|anda|untuk|di|bawah|ini|
             here|below|ya|ialah|nomor|number|kodenya)\b
    )*
    """
)
_MAX_GAP = 40          # karakter celah maksimum antara label dan kode
_WINDOW = 80           # panjang jendela yang dipindai setelah label

# ------------------------------------------------------- pembersih HTML ------
_COMMENT_RE = re.compile(r"(?s)<!--.*?-->")
# Blok yang isinya BUKAN teks pesan: CSS, JS, head, preheader tersembunyi.
_NONCONTENT_RE = re.compile(
    r"(?is)<(style|script|head|title|noscript|svg|xml)\b[^>]*>.*?</\1\s*>"
)
# Wadah tersembunyi (display:none) sering berisi teks preheader acak.
_HIDDEN_RE = re.compile(
    r"""(?is)<(\w+)\b[^>]*style\s*=\s*["'][^"']*(?:display\s*:\s*none|mso-hide\s*:\s*all|
        visibility\s*:\s*hidden)[^"']*["'][^>]*>.*?</\1\s*>""",
    re.X,
)
_BLOCK_TAG = re.compile(
    r"(?i)</?(?:p|div|td|th|tr|table|tbody|thead|tfoot|li|ul|ol|h[1-6]|br|hr|"
    r"section|article|header|footer|blockquote|pre|center|font|span|a|strong|b|em)\b[^>]*>"
)
TAG_RE = re.compile(r"<[^>]+>")
# Kode di dalam tag HTML berukuran besar (font-size/heading) — dicek sebelum strip.
_BIG_TAG = re.compile(
    r"(?is)<[^>]*(?:font-size\s*:\s*(?:1[6-9]|[2-9]\d)px|font-size\s*:\s*[2-9]em|"
    r"<h[1-3]\b)[^>]*>(.{0,120}?)</[^>]+>"
)
# Kode yang berdiri sendiri di barisnya.
_OWN_LINE_RE = re.compile(r"(?m)^[ \t]*(\d(?:[ \u00a0]?\d){3,7})[ \t]*$")


def _clean(token: str, allow_year: bool = False) -> str | None:
    """Rapikan kandidat: buang spasi pemisah, tolak kata biasa dan tahun."""
    code = re.sub(r"[ \u00a0]", "", token or "")
    if not re.fullmatch(r"[A-Z0-9]{2,6}[-–][A-Z0-9]{2,6}|\d{4,8}", code):
        return None
    if _STOPWORD.match(code):
        return None
    if not allow_year and _YEAR.match(code):
        return None
    return code


def is_email(value: str) -> bool:
    return bool(EMAIL_RE.match(value.strip()))


def strip_html(html: str) -> str:
    """HTML → teks datar. CSS/JS/komentar dibuang, tag blok jadi newline."""
    if not html:
        return ""
    text = _COMMENT_RE.sub(" ", html)
    text = _NONCONTENT_RE.sub("\n", text)
    text = _HIDDEN_RE.sub("\n", text)
    text = _BLOCK_TAG.sub("\n", text)
    text = TAG_RE.sub(" ", text)
    text = html_unescape(text).replace("\u00a0", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n[ \t]*", "\n", text)
    text = re.sub(r"\n{2,}", "\n", text)
    return text.strip()


def _code_after_labels(text: str) -> str | None:
    """Token pertama yang menempel pada label — bukan kandidat terpanjang.

    Label dipindai berurutan. Untuk tiap label, jendela 80 karakter setelahnya
    discan dari kiri; token pertama yang celahnya "bersih" (hanya spasi/tanda
    baca/kata sambung) langsung dipakai. Ini yang membuat
    "your verification code is 847291" selalu menghasilkan 847291, bukan angka
    lain yang kebetulan panjang di bagian lain pesan.
    """
    for label in _LABEL_RE.finditer(text):
        window = text[label.end(): label.end() + _WINDOW]
        for token in _TOKEN_RE.finditer(window):
            gap = window[: token.start()]
            if not _GAP_RE.fullmatch(gap):
                break                       # ada teks lain → kode label tak ada
            if len(gap) > _MAX_GAP:
                break
            code = _clean(token.group(1), allow_year=True)
            if code:
                return code
    return None


def _code_near_reversed_label(text: str) -> str | None:
    """Pola terbalik: "847291 is your verification code" / "G-482913 is your ...".

    Token tepat SEBELUM label, dengan celah bersih di antaranya.
    """
    for label in _LABEL_RE.finditer(text):
        head = text[max(0, label.start() - _WINDOW): label.start()]
        for token in reversed(list(_TOKEN_RE.finditer(head))):
            gap = head[token.end():]
            if not _GAP_RE.fullmatch(gap):
                break
            if len(gap) > _MAX_GAP:
                break
            code = _clean(token.group(1), allow_year=True)
            if code:
                return code
    return None


def extract_code(*parts: str) -> str | None:
    """Ambil kode verifikasi dari subject/body (HTML atau teks).

    Urutan prioritas:
      1. token yang menempel pada label OTP (paling akurat)
      2. token tepat sebelum label ("847291 is your verification code")
      3. kode di elemen HTML besar (font-size/heading)
      4. kode yang berdiri sendiri di barisnya
      5. digit berdiri sendiri, buang yang mirip tahun
      6. alfanumerik gaya XXX-XXX
    """
    raw_html = [p for p in parts if p and "<" in p]
    # teks: versi HTML dibersihkan (tanpa CSS), plus semua part non-HTML apa adanya
    chunks: list[str] = []
    for p in parts:
        if not p:
            continue
        chunks.append(strip_html(p) if "<" in p else p)
    text = "\n".join(chunks)
    if not text.strip():
        return None

    # 1) label → kode
    for candidate_text in [text, *(_strip for _strip in chunks)]:
        found = _code_after_labels(candidate_text)
        if found:
            return found

    # 2) kode → label ("847291 is your verification code")
    found = _code_near_reversed_label(text)
    if found:
        return found

    # 3) elemen HTML besar
    for raw in raw_html:
        for match in _BIG_TAG.finditer(raw):
            code = _clean(strip_html(match.group(1)))
            if code:
                return code

    # 4) kode di barisnya sendiri
    for match in _OWN_LINE_RE.finditer(text):
        code = _clean(match.group(1))
        if code:
            return code

    # 5) digit berdiri sendiri
    for match in _TOKEN_RE.finditer(text):
        code = _clean(match.group(1))
        if code:
            return code

    # 6) alfanumerik gabungan
    alnum = _ALNUM_RE.search(text)
    if alnum:
        return alnum.group(1)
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
        result = payload.get("result")
        if isinstance(result, dict):
            result = result.get("emails") or result.get("data") or []
        return result or []

    async def get_email(self, email_id: str) -> dict[str, Any]:
        resp = await self._client.get(f"/inbox/{email_id}")
        resp.raise_for_status()
        payload = resp.json()
        return payload.get("result") or payload.get("email") or {}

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
