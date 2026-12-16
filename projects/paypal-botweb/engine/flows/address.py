"""Isi alamat billing dari wordlist Indonesia (acak)."""

from __future__ import annotations

import json
import random
from typing import Any

from config import DATA_DIR
from core.humanize import move_and_click, type_text
from core.logger import log
from flows.common import wait_any

ADDRESS_FILE = DATA_DIR / "addresses_id.jsonl"


def random_address() -> dict:
    rows = [json.loads(line) for line in ADDRESS_FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        raise RuntimeError("wordlist alamat kosong")
    return random.choice(rows)


def random_phone() -> str:
    return "08" + "".join(random.choice("0123456789") for _ in range(10))


def _fill(page: Any, key: str, value: str) -> bool:
    loc = wait_any(page, key, 8000)
    if loc is None:
        return False
    try:
        move_and_click(page, loc, f"address.{key}")
        tag = (loc.evaluate("el => el.tagName") or "").lower()
        if tag == "select":
            loc.select_option(label=value)
        else:
            loc.fill("")
            type_text(loc, value, f"address.{key}")
        return True
    except Exception as exc:  # noqa: BLE001
        log("address", f"gagal isi {key}: {exc}", status="warn")
        return False


def run(page: Any) -> dict:
    data = random_address()
    filled = {
        "address1": _fill(page, "address_line", data["address1"]),
        "city": _fill(page, "address_city", data["city"]),
        "state": _fill(page, "address_state", data["state"]),
        "zip": _fill(page, "address_zip", data["zip"]),
        "phone": _fill(page, "address_phone", random_phone()),
    }
    log("address", f"alamat terisi: {data['city']}, {data['state']} {data['zip']} ({sum(filled.values())}/5 field)")
    return {**data, "filled": filled}
