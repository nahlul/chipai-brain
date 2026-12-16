"""Peluncuran browser: patchright (Chromium stealth), satu browser, dua tab.

Tab A = PayPal, tab B = temp mail. Context dibuat per akun supaya cookie bersih,
browser tetap satu instance.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Any

from patchright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

from core.logger import log

STEALTH_JS = """
Object.defineProperty(navigator, 'webdriver', { get: () => undefined });
Object.defineProperty(navigator, 'languages', { get: () => ['id-ID', 'id', 'en-US', 'en'] });
Object.defineProperty(navigator, 'plugins', {
  get: () => [
    { name: 'PDF Viewer', filename: 'internal-pdf-viewer' },
    { name: 'Chrome PDF Viewer', filename: 'internal-pdf-viewer' },
    { name: 'Chromium PDF Viewer', filename: 'internal-pdf-viewer' },
  ],
});
Object.defineProperty(navigator, 'hardwareConcurrency', { get: () => 8 });
Object.defineProperty(navigator, 'deviceMemory', { get: () => 8 });
if (!window.chrome) { window.chrome = {}; }
window.chrome.runtime = window.chrome.runtime || {};
const origQuery = window.navigator.permissions && window.navigator.permissions.query;
if (origQuery) {
  window.navigator.permissions.query = (p) =>
    p.name === 'notifications'
      ? Promise.resolve({ state: Notification.permission })
      : origQuery(p);
}
"""

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@dataclass
class Session:
    pw: Playwright
    browser: Browser
    context: BrowserContext
    paypal: Page
    tempmail: Page | None = None

    def close(self) -> None:
        for obj in (self.context, self.browser):
            try:
                obj.close()
            except Exception:  # noqa: BLE001
                pass


def _viewport() -> dict[str, int]:
    return {
        "width": random.randint(1366, 1920),
        "height": random.randint(768, 1080),
    }


def launch(headless: bool = False) -> tuple[Playwright, Browser]:
    pw = sync_playwright().start()
    args = [
        "--disable-blink-features=AutomationControlled",
        "--disable-features=IsolateOrigins,site-per-process",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    try:
        browser = pw.chromium.launch(channel="chrome", headless=headless, args=args)
        log("browser", "launch channel=chrome")
    except Exception:  # noqa: BLE001
        browser = pw.chromium.launch(headless=headless, args=args)
        log("browser", "launch chromium (fallback)")
    return pw, browser


def new_session(browser: Browser) -> Session:
    """Context bersih + tab A (PayPal) dan tab B (temp mail)."""
    context = browser.new_context(
        viewport=_viewport(),
        locale="id-ID",
        timezone_id="Asia/Jakarta",
        user_agent=USER_AGENT,
        accept_downloads=True,
        color_scheme="light",
    )
    context.add_init_script(STEALTH_JS)
    paypal = context.new_page()
    paypal.set_default_timeout(20000)
    tempmail = context.new_page()
    tempmail.set_default_timeout(20000)
    return Session(pw=None, browser=browser, context=context, paypal=paypal, tempmail=tempmail)


def bring(page: Any) -> None:
    try:
        page.bring_to_front()
    except Exception:  # noqa: BLE001
        pass
