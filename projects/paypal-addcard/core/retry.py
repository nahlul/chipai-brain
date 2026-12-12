"""Retry dengan backoff + screenshot pada percobaan terakhir."""

from __future__ import annotations

import time
from typing import Any, Callable, TypeVar

from core.logger import log

T = TypeVar("T")


class StepFailed(RuntimeError):
    """Step gagal setelah semua percobaan habis."""

    def __init__(self, step: str, cause: BaseException):
        super().__init__(f"{step}: {cause}")
        self.step = step
        self.cause = cause


def retry(
    fn: Callable[..., T],
    *args: Any,
    step: str,
    attempts: int = 3,
    backoff: float = 2.0,
    page: Any = None,
    shot_dir: Any = None,
    **kwargs: Any,
) -> T:
    last: BaseException | None = None
    for i in range(1, max(1, attempts) + 1):
        try:
            return fn(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001
            last = exc
            log(step, f"percobaan {i}/{attempts} gagal: {exc}", status="retry")
            if i < attempts:
                time.sleep(backoff * i)
    if page is not None and shot_dir is not None:
        try:
            shot_dir.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(shot_dir / f"{step}.png"))
            log(step, f"screenshot: {shot_dir / (step + '.png')}", status="shot")
        except Exception:  # noqa: BLE001
            pass
    raise StepFailed(step, last or RuntimeError("gagal tanpa exception")) from last
