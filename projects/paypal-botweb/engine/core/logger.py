"""Logging terstruktur: console ringkas + JSON line per event.

Aturan: password, nomor kartu penuh, dan CVV tidak pernah masuk log.
"""

from __future__ import annotations

import json
import sys
import time
import uuid
from pathlib import Path
from typing import Any

from loguru import logger

from config import LOGS_DIR, Settings

_run_id: str = ""


def new_run_id() -> str:
    global _run_id
    _run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    return _run_id


def run_id() -> str:
    return _run_id or new_run_id()


def _json_sink(path: Path):
    def sink(message) -> None:
        rec = message.record
        extra: dict[str, Any] = rec["extra"]
        line = {
            "ts": rec["time"].isoformat(),
            "run_id": extra.get("run_id", ""),
            "step": extra.get("step", ""),
            "status": extra.get("status", rec["level"].name.lower()),
            "detail": rec["message"],
        }
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line, ensure_ascii=False) + "\n")

    return sink


def setup_logging(settings: Settings) -> Path:
    logger.remove()
    logger.add(
        sys.stderr,
        level=settings.log_level,
        format="<green>{time:HH:mm:ss}</green> <level>{level: <7}</level> {message}",
        colorize=True,
    )
    path = LOGS_DIR / f"run-{run_id()}.jsonl"
    logger.add(_json_sink(path), level="DEBUG", enqueue=True)
    return path


def log(step: str, detail: str, status: str = "info", **extra: Any) -> None:
    logger.bind(run_id=run_id(), step=step, status=status, **extra).info(detail)


def mask_card(number: str) -> str:
    digits = "".join(c for c in number if c.isdigit())
    if len(digits) < 5:
        return "****"
    return f"{digits[:4]} **** **** {digits[-4:]}"
