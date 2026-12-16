"""Utilitas bersama flow: muat selector, tunggu elemen, baca teks, klasifikasi."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from config import DATA_DIR

_SELECTORS: dict[str, list[str]] | None = None


def selectors() -> dict[str, list[str]]:
    global _SELECTORS
    if _SELECTORS is None:
        _SELECTORS = json.loads((DATA_DIR / "selectors.json").read_text(encoding="utf-8"))
    return _SELECTORS or {}


def sel(key: str) -> list[str]:
    return selectors()[key]


def wait_any(page: Any, key_or_list: str | list[str], timeout_ms: int = 15000) -> Any | None:
    """Tunggu salah satu selector muncul dan terlihat; kembalikan locator atau None."""
    options = sel(key_or_list) if isinstance(key_or_list, str) else key_or_list
    deadline = time.time() + timeout_ms / 1000.0
    while time.time() < deadline:
        for s in options:
            try:
                loc = page.locator(s).first
                if loc.count() and loc.is_visible() and loc.is_enabled():
                    return loc
            except Exception:  # noqa: BLE001
                continue
        page.wait_for_timeout(300)
    return None


def body_text(page: Any) -> str:
    try:
        return page.inner_text("body", timeout=5000)
    except Exception:  # noqa: BLE001
        return ""


def has_marker(text: str, key: str) -> bool:
    low = (text or "").lower()
    return any(m in low for m in sel(key))


def classify(text: str) -> tuple[str, str]:
    """Klasifikasi hasil akhir. Prioritas SUCCESS > VERIFY_BLOCKED > FAILED."""
    if not (text or "").strip():
        return "FAILED", "halaman tidak terbaca"
    if has_marker(text, "success_markers"):
        return "SUCCESS", "kartu tersimpan di akun"
    if has_marker(text, "blocked_markers"):
        return "VERIFY_BLOCKED", "butuh verifikasi lanjutan"
    if has_marker(text, "fail_markers"):
        return "FAILED", "ditolak PayPal"
    return "FAILED", "tidak ada penanda status yang dikenali"


def shot(page: Any, run_id: str, name: str) -> str:
    from config import SHOTS_DIR

    folder = SHOTS_DIR / run_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{name}.png"
    try:
        page.screenshot(path=str(path))
        return str(path)
    except Exception:  # noqa: BLE001
        return ""
