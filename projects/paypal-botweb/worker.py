"""Worker bersama: temp-mail, sesi Telegram, dan eksekusi job tambah kartu.

Dipakai oleh bot Telegram (bot.py) dan API web (app.py). Satu job dijalankan
pada satu waktu karena browser dan profil Telegram tidak boleh dipakai paralel.
"""

from __future__ import annotations

import asyncio
import os
import queue
import random
import sys
import threading
import time
from pathlib import Path
from typing import Any, Callable

PROJECT_ROOT = Path(__file__).resolve().parent
ENGINE = PROJECT_ROOT / "engine"
if str(ENGINE) not in sys.path:
    sys.path.insert(0, str(ENGINE))

import db  # noqa: E402

# ------------------------------------------------------------------ engine import

from config import Settings, load_settings  # noqa: E402
from core import browser as engine_browser  # noqa: E402
from core.logger import log as engine_log, new_run_id, setup_logging  # noqa: E402
from flows import login as flow_login  # noqa: E402
from flows import tg_login  # noqa: E402
from flows import verify as flow_verify  # noqa: E402
from flows import card as flow_card  # noqa: E402
from runner import validate_account, validate_card  # noqa: E402

# ------------------------------------------------------------------ state

BROWSER_LOCK = threading.Lock()      # satu pemakai profil/browser pada satu waktu
_work: "queue.Queue[str]" = queue.Queue()
_worker_started = threading.Event()
_current_job: str | None = None

TG_STATE: dict[str, Any] = {"state": "idle", "since": 0.0, "message": "", "qr": 0.0}
TG_LOCK = threading.Lock()

CODE_NAMES = (
    "raka", "nabila", "dimas", "sinta", "bayu", "citra", "fajar", "gita",
    "indra", "kirana", "lutfi", "maya", "naufal", "putri", "rizky", "salsa",
)


# ------------------------------------------------------------------ logging -> db


def _sink(message: Any) -> None:
    job_id = _current_job
    if not job_id:
        return
    rec = message.record
    extra = rec.get("extra") or {}
    try:
        db.add_event(job_id, str(extra.get("step", "")), str(extra.get("status", "info")),
                     str(rec.get("message", "")))
    except Exception:  # noqa: BLE001
        pass


def _setup_engine_logging() -> Settings:
    settings = load_settings()
    setup_logging(settings)
    from loguru import logger

    logger.add(_sink, level="DEBUG")
    return settings


# ------------------------------------------------------------------ temp mail


def _api():
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "tempmail_client", ENGINE / "tempmail_client.py"
    )
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def make_address() -> str:
    mod = _api()

    async def run() -> str:
        client = mod.TempMail()
        try:
            domains = await client.domains()
        finally:
            await client.close()
        if not domains:
            raise RuntimeError("domain temp-mail tidak tersedia")
        name = random.choice(CODE_NAMES) + str(random.randint(100, 999))
        return f"{name}@{random.choice(domains)}"

    return asyncio.run(run())


def inbox(address: str, limit: int = 20) -> list[dict]:
    mod = _api()

    async def run() -> list[dict]:
        client = mod.TempMail()
        try:
            return await client.list_emails(address, limit=limit)
        finally:
            await client.close()

    return asyncio.run(run())


def latest_code(address: str, timeout: int = 120, poll: float = 5.0) -> str:
    """Pantau inbox sampai kode OTP muncul (atau timeout -> string kosong)."""
    mod = _api()
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            mails = inbox(address, limit=10)
        except Exception:  # noqa: BLE001
            mails = []
        for mail in mails:
            text = " ".join(str(mail.get(k) or "") for k in ("subject", "body", "text", "html", "preview"))
            code = mod.extract_code(text)
            if code:
                return code
        time.sleep(poll)
    return ""


# ------------------------------------------------------------------ sesi Telegram


def tg_status() -> dict:
    qr = PROJECT_ROOT / "data" / "tg_qr.png"
    return {
        **TG_STATE,
        "qr_path": str(qr),
        "qr_url": f"/tg/qr.png?t={int(qr.stat().st_mtime) if qr.exists() else 0}",
        "qr_exists": qr.exists(),
    }


def _tg_worker(minutes: int) -> None:
    from patchright.sync_api import sync_playwright

    settings = _setup_engine_logging()
    TG_STATE.update(state="starting", since=time.time(), message="membuka Telegram Web")
    with TG_LOCK:
        with sync_playwright() as pw:
            ctx = pw.chromium.launch_persistent_context(
                str(tg_login.profile_dir(settings)),
                headless=True,
                viewport={"width": 1280, "height": 800},
                locale="en-US",
                timezone_id="Asia/Jakarta",
                args=["--disable-blink-features=AutomationControlled"],
            )
            try:
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                tg_login.open_web(page, settings)
                if tg_login.is_logged_in(page):
                    TG_STATE.update(state="connected", since=time.time(), message="sesi masih aktif")
                    return
                path = tg_login.show_qr(page, settings)
                if not path:
                    TG_STATE.update(state="error", since=time.time(),
                                    message="QR tidak bisa diambil dari halaman Telegram")
                    return
                qr_path = Path(path)
                TG_STATE.update(
                    state="qr", since=time.time(),
                    message="scan QR dari HP: Telegram → Settings → Devices → Add Device",
                    qr=qr_path.stat().st_mtime,
                )
                # Token QR Telegram berganti tiap ~30 detik: tangkap ulang terus
                # supaya yang tampil di /tg/qr.png selalu versi terbaru.
                deadline = time.time() + minutes * 60
                ok = False
                while time.time() < deadline:
                    if tg_login.is_logged_in(page):
                        page.wait_for_timeout(15000)
                        ok = tg_login.is_logged_in(page)
                        if ok:
                            break
                        continue
                    fresh = tg_login.capture_qr(page, qr_path)
                    if fresh and qr_path.exists():
                        TG_STATE.update(qr=qr_path.stat().st_mtime,
                                        message="QR diperbarui — scan sekarang")
                    page.wait_for_timeout(5000)
                TG_STATE.update(
                    state="connected" if ok else "expired",
                    since=time.time(),
                    message="Telegram tersambung" if ok else "QR kedaluwarsa / belum discan",
                )
            except Exception as exc:  # noqa: BLE001
                TG_STATE.update(state="error", since=time.time(), message=str(exc)[:200])
            finally:
                ctx.close()


def tg_connect(minutes: int = 10) -> dict:
    """Mulai login Telegram di background (headless), QR ditulis ke data/tg_qr.png."""
    with TG_LOCK:
        pass  # tidak menahan lock di sini; worker memegangnya
    if TG_STATE.get("state") in ("starting", "qr"):
        return tg_status()
    threading.Thread(target=_tg_worker, args=(minutes,), daemon=True).start()
    return tg_status()


def tg_logged_in() -> bool:
    """Cek sesi Telegram tanpa menampilkan jendela."""
    from patchright.sync_api import sync_playwright

    settings = load_settings()
    with TG_LOCK:
        with sync_playwright() as pw:
            try:
                ctx = pw.chromium.launch_persistent_context(
                    str(tg_login.profile_dir(settings)), headless=True,
                    viewport={"width": 1280, "height": 800}, locale="en-US",
                    timezone_id="Asia/Jakarta",
                )
            except Exception:  # noqa: BLE001
                return False
            try:
                page = ctx.pages[0] if ctx.pages else ctx.new_page()
                tg_login.open_web(page, settings)
                return tg_login.is_logged_in(page)
            finally:
                ctx.close()


# ------------------------------------------------------------------ verifikasi OTP

VERIFY_BLOCKED = getattr(flow_verify, "VerifyBlocked", RuntimeError)


def is_temp_address(address: str) -> bool:
    """True bila domain email termasuk penyedia temp-mail yang kita pakai."""
    try:
        domain = address.split("@", 1)[1].lower()
    except IndexError:
        return False
    try:
        mod = _api()
        import asyncio as _a

        async def run() -> list[str]:
            client = mod.TempMail()
            try:
                return await client.domains()
            finally:
                await client.close()

        return domain in {d.lower() for d in _a.run(run())}
    except Exception:  # noqa: BLE001
        return False


def verify_via_api(paypal, email: str, settings: Settings, run_id: str) -> str:
    """Isi kode verifikasi PayPal dengan membaca inbox temp-mail lewat API."""
    if not flow_verify.is_verify_page(paypal) and not flow_verify.is_choose_page(paypal):
        engine_log("verify", "tidak ada halaman verifikasi, lanjut")
        return "none"

    if flow_verify.is_choose_page(paypal):
        if not flow_verify.choose_email_option(paypal, run_id):
            raise VERIFY_BLOCKED("opsi 'Get an email' tidak ditemukan")
    else:
        engine_log("verify", "halaman verifikasi langsung (tanpa pilihan metode)")

    timeout = max(int(getattr(settings, "otp_timeout", 180) or 180), 60)
    engine_log("verify", f"menunggu OTP di inbox {email} (timeout={timeout}s)")
    code = latest_code(email, timeout=timeout)
    if not code:
        from flows.common import shot

        shot(paypal, run_id, "otp_timeout")
        raise VERIFY_BLOCKED("otp_timeout: kode tidak masuk ke inbox sampai batas waktu")

    paypal.bring_to_front()
    flow_verify.submit_code(paypal, code)
    paypal.wait_for_timeout(6000)
    if not flow_verify.wait_summary(paypal):
        from flows.common import shot

        shot(paypal, run_id, "summary_timeout")
        raise VERIFY_BLOCKED(f"tidak sampai halaman akun (url={paypal.url})")
    engine_log("verify", "login terverifikasi lewat OTP email")
    return "email"


# ------------------------------------------------------------------ job


def _telegram_page(settings: Settings):
    """Context persisten Telegram untuk membaca kode OTP (harus sudah login)."""
    from patchright.sync_api import sync_playwright

    pw = sync_playwright().start()
    ctx = pw.chromium.launch_persistent_context(
        str(tg_login.profile_dir(settings)), headless=True,
        viewport={"width": 1280, "height": 800}, locale="en-US",
        timezone_id="Asia/Jakarta",
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    return pw, ctx, page


def run_job_now(job_id: str) -> dict:
    """Jalankan satu job (dipanggil worker thread)."""
    global _current_job
    job = db.get_job(job_id)
    if not job:
        return {"status": "FAILED", "reason": "job tidak ditemukan"}

    settings = _setup_engine_logging()
    run_id = new_run_id()
    db.update_job(job_id, status="RUNNING", step="validasi")
    _current_job = job_id
    result = {"status": "FAILED", "reason": "", "step": "start", "screenshot": ""}
    tg_pw = tg_ctx = tg_page = None
    pw = browser_obj = None
    try:
        account = validate_account(job["email"], job["password"])
        card = validate_card(job["cc"], job["exp"], job["cvv"], job.get("holder", ""))
        db.update_job(job_id, step="telegram", card_last4=card.number[-4:])
        engine_log("job", f"job {job_id} mulai: {account.email} ****{card.number[-4:]}")

        otp_mode = os.getenv("PAYPAL_OTP_VIA", "api").strip().lower()
        need_tg = otp_mode == "telegram" or not is_temp_address(job["email"])
        if need_tg:
            with TG_LOCK:
                tg_pw, tg_ctx, tg_page = _telegram_page(settings)
                tg_login.open_web(tg_page, settings)
                if not tg_login.is_logged_in(tg_page):
                    db.update_job(job_id, status="NEED_TELEGRAM", step="telegram",
                                  reason="akun ini bukan email temp-mail, jadi OTP harus dibaca dari "
                                         "Telegram Web yang belum login — scan QR dulu")
                    engine_log("job", "OTP butuh Telegram Web, sesi belum login", status="warn")
                    return {"status": "NEED_TELEGRAM", "reason": "Telegram belum login",
                            "step": "telegram", "screenshot": ""}
        else:
            engine_log("job", f"OTP dibaca lewat API temp-mail untuk {job['email']}")

        with BROWSER_LOCK:
            db.update_job(job_id, step="paypal")
            pw, browser_obj = engine_browser.launch(settings.headless)
            session = engine_browser.new_session(browser_obj)
            try:
                flow_login.run(session.paypal, account.email, account.password, run_id,
                               tg_page if need_tg else None)
                db.update_job(job_id, step="verify")
                if otp_mode == "telegram" or (need_tg and tg_page is not None):
                    flow_verify.run(session.paypal, tg_page, account.email, settings, run_id)
                else:
                    verify_via_api(session.paypal, account.email, settings, run_id)
                db.update_job(job_id, step="card")
                status, reason = flow_card.run(
                    session.paypal,
                    {"number": card.number, "exp": card.exp, "cvv": card.cvv, "holder": card.holder},
                    run_id,
                )
                shot = ""
                try:
                    shot = str(flow_card.shot(session.paypal, run_id, f"final_{status.lower()}"))
                except Exception:  # noqa: BLE001
                    pass
                result = {"status": status, "reason": reason, "step": "card", "screenshot": shot}
            finally:
                session.close()
    except flow_verify.VerifyBlocked as exc:
        result = {"status": "VERIFY_BLOCKED", "reason": str(exc)[:300], "step": "verify", "screenshot": ""}
    except Exception as exc:  # noqa: BLE001
        result = {"status": "FAILED", "reason": str(exc)[:300], "step": "error", "screenshot": ""}
    finally:
        for obj in (browser_obj, tg_ctx):
            try:
                if obj:
                    obj.close()
            except Exception:  # noqa: BLE001
                pass
        try:
            if pw:
                pw.stop()
        except Exception:  # noqa: BLE001
            pass
        try:
            if tg_pw:
                tg_pw.stop()
        except Exception:  # noqa: BLE001
            pass
        _current_job = None

    db.update_job(job_id, status=result["status"], step=result["step"],
                  reason=result["reason"], screenshot=result.get("screenshot", ""))
    db.add_event(job_id, "result", result["status"].lower(), result["reason"])
    db.clear_secrets(job_id)
    return result


def _loop() -> None:
    while True:
        job_id = _work.get()
        try:
            run_job_now(job_id)
        except Exception as exc:  # noqa: BLE001
            db.update_job(job_id, status="FAILED", reason=f"worker: {exc}"[:300])
            db.clear_secrets(job_id)
        finally:
            _work.task_done()


def start_worker() -> None:
    if _worker_started.is_set():
        return
    threading.Thread(target=_loop, daemon=True, name="job-worker").start()
    _worker_started.set()


def enqueue(job_id: str) -> None:
    start_worker()
    _work.put(job_id)


def submit(source: str, owner: str, email: str, password: str, cc: str, exp: str,
           cvv: str, holder: str = "") -> str:
    job_id = db.create_job(source, owner, email, password, cc, exp, cvv, holder)
    db.add_event(job_id, "queue", "info", f"job diterima dari {source}")
    enqueue(job_id)
    return job_id
