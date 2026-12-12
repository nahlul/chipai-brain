"""Perilaku manusiawi: ketik per karakter, gerak mouse bertahap, scroll acak."""

from __future__ import annotations

import random
import time
from typing import Any

from core.logger import log


def _sleep(lo: float, hi: float) -> None:
    time.sleep(random.uniform(lo, hi))


def type_text(locator: Any, text: str, step: str = "humanize.type") -> None:
    """Ketik per karakter dengan delay acak; sesekali salah ketik lalu backspace."""
    for ch in text:
        locator.type(ch, delay=random.uniform(60, 160))
        if random.random() < 0.04:
            locator.type(random.choice("abcdefghijklmnopqrstuvwxyz0123456789"), delay=70)
            _sleep(0.08, 0.2)
            locator.press("Backspace")
    log(step, f"{len(text)} karakter diketik")


def move_and_click(page: Any, locator: Any, step: str = "humanize.click") -> None:
    """Gerakkan mouse bertahap ke tengah elemen, lalu klik."""
    try:
        box = locator.bounding_box()
    except Exception:  # noqa: BLE001
        box = None
    if not box:
        locator.click()
        return
    tx = box["x"] + box["width"] / 2
    ty = box["y"] + box["height"] / 2
    sx, sy = random.uniform(20, 300), random.uniform(20, 300)
    steps = random.randint(12, 22)
    for i in range(1, steps + 1):
        t = i / steps
        page.mouse.move(sx + (tx - sx) * t, sy + (ty - sy) * t)
        time.sleep(random.uniform(0.008, 0.02))
    _sleep(0.05, 0.18)
    page.mouse.click(tx, ty)
    log(step, "klik elemen")


def light_scroll(page: Any) -> None:
    """Scroll acak ringan sebelum submit form."""
    for _ in range(random.randint(1, 3)):
        page.mouse.wheel(0, random.randint(80, 260))
        _sleep(0.15, 0.4)
    page.mouse.wheel(0, -random.randint(40, 160))
    _sleep(0.1, 0.3)


def human_pause(lo: float = 0.4, hi: float = 1.4) -> None:
    _sleep(lo, hi)
