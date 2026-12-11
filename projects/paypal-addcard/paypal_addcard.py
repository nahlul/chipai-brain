#!/usr/bin/env python3
"""
paypal_addcard.py — Asisten penambahan kartu ke akun PayPal pribadi.

Alur:
  1. Buka browser (jendela nyata, profil persisten)
  2. Login PayPal: email -> password
  3. Ambil kode verifikasi (OTP) dari email lewat web lokal / IMAP / manual
  4. Buka menu Kartu -> tambahkan kartu -> isi data
  5. Klasifikasi status: BERHASIL / PENDING / GAGAL
  6. Kirim hasil ke bot Telegram (opsional)

Pemakaian:
  python paypal_addcard.py                 # mode interaktif
  python paypal_addcard.py --selftest      # tes komponen tanpa buka PayPal
  python paypal_addcard.py --otp-only      # cuma buka web OTP

Konfigurasi: file .env di folder yang sama, atau variabel environment.
"""

from __future__ import annotations

import argparse
import base64
import email
import imaplib
import json
import os
import re
import sys
import threading
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROFILE_DIR = HERE / ".profile"
SHOT_DIR = HERE / "shots"
SHOT_DIR.mkdir(exist_ok=True)
PROFILE_DIR.mkdir(exist_ok=True)

OTP_PORT_DEFAULT = 8099

# ---------------------------------------------------------------- konfigurasi


def load_env(path: Path = HERE / ".env") -> None:
    """Parser .env sederhana (tanpa dependensi)."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


def cfg(key: str, default: str = "") -> str:
    return os.environ.get(key, default).strip()


# ---------------------------------------------------------------- OTP store

OTP_STATE = {
    "code": "",
    "source": "",
    "updated": 0.0,
    "status": "menunggu",
    "history": [],  # list of dict(code, source, ts)
}
OTP_LOCK = threading.Lock()


def otp_set(code: str, source: str, status: str = "kode diterima") -> None:
    code = (code or "").strip()
    if not code:
        return
    with OTP_LOCK:
        OTP_STATE["code"] = code
        OTP_STATE["source"] = source
        OTP_STATE["updated"] = time.time()
        OTP_STATE["status"] = status
        OTP_STATE["history"].insert(0, {"code": code, "source": source, "ts": time.time()})
        del OTP_STATE["history"][10:]


def otp_get() -> dict:
    with OTP_LOCK:
        return dict(OTP_STATE)


def otp_wait(timeout: int = 180, min_ts: float = 0.0) -> str:
    """Tunggu kode baru (lebih baru dari min_ts) muncul."""
    end = time.time() + timeout
    while time.time() < end:
        st = otp_get()
        if st["code"] and st["updated"] >= min_ts:
            return st["code"]
        time.sleep(1)
    return ""


# ---------------------------------------------------------------- web OTP


OTP_PAGE = """<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>OTP — PayPal Add Card</title>
<style>
:root{--bg:#0b0b0c;--panel:#131316;--line:#24242a;--txt:#ececf1;--muted:#9a9aa6;--acc:#3b82f6;--ok:#22c55e;--warn:#f59e0b}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--txt);font:15px/1.55 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;
     display:flex;align-items:center;justify-content:center;min-height:100vh;padding:24px}
.card{width:100%;max-width:520px;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:28px}
h1{margin:0 0 4px;font-size:18px;font-weight:600;letter-spacing:-.01em}
.sub{color:var(--muted);font-size:13px;margin-bottom:22px}
.code{font:600 40px/1.1 ui-monospace,SFMono-Regular,Menlo,monospace;letter-spacing:.22em;
      padding:18px 0;text-align:center;background:#0e0e11;border:1px solid var(--line);border-radius:10px}
.code.empty{color:#3f3f48;font-size:22px;letter-spacing:.08em}
.row{display:flex;justify-content:space-between;font-size:12.5px;color:var(--muted);margin-top:10px}
form{display:flex;gap:10px;margin-top:22px}
input{flex:1;background:#0e0e11;border:1px solid var(--line);color:var(--txt);border-radius:9px;padding:12px 14px;
      font:500 16px ui-monospace,monospace;letter-spacing:.14em;outline:none}
input:focus{border-color:var(--acc)}
button{background:var(--acc);color:#fff;border:0;border-radius:9px;padding:12px 20px;font-weight:600;cursor:pointer}
button:hover{filter:brightness(1.08)}
.hist{margin-top:24px;border-top:1px solid var(--line);padding-top:14px;font-size:13px;color:var(--muted)}
.hist div{padding:5px 0;font-family:ui-monospace,monospace}
.dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--warn);margin-right:7px;vertical-align:1px}
.dot.ok{background:var(--ok)}
</style></head>
<body><div class="card">
  <h1>Kode Verifikasi PayPal</h1>
  <div class="sub">Halaman ini membaca kode dari kotak email yang dikonfigurasi. Bisa juga diisi manual.</div>
  <div id="code" class="code empty">— — — — — —</div>
  <div class="row"><span id="src">sumber: —</span><span id="age">—</span></div>
  <form onsubmit="return kirim(event)">
    <input id="manual" placeholder="isi manual" autocomplete="off" inputmode="numeric" maxlength="8">
    <button type="submit">Set</button>
  </form>
  <div class="hist"><div id="status">status: menunggu</div><div id="hist"></div></div>
</div>
<script>
async function tick(){
  try{
    const r = await fetch('/state',{cache:'no-store'});
    const s = await r.json();
    const el = document.getElementById('code');
    if(s.code && s.status!=='terpakai'){
      el.textContent = s.code.split('').join(' ');
      el.classList.remove('empty');
    } else { el.textContent='— — — — — —'; el.classList.add('empty'); }
    document.getElementById('src').textContent = 'sumber: ' + (s.source || '—');
    document.getElementById('status').innerHTML = '<span class="dot '+(s.code?'ok':'')+'"></span>status: ' + s.status;
    const age = s.updated ? Math.round(Date.now()/1000 - s.updated) : null;
    document.getElementById('age').textContent = age===null ? '—' : (age+'s lalu');
    document.getElementById('hist').innerHTML = (s.history||[]).slice(1,6)
      .map(h=>'<div>'+h.code+' &nbsp;<span style="opacity:.5">'+h.source+'</span></div>').join('');
  }catch(e){}
}
async function kirim(ev){
  ev.preventDefault();
  const v = document.getElementById('manual').value.replace(/\\D/g,'');
  if(!v) return false;
  await fetch('/set',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:v})});
  document.getElementById('manual').value='';
  tick(); return false;
}
setInterval(tick, 1500); tick();
</script></body></html>
"""


class OtpHandler(BaseHTTPRequestHandler):
    server_version = "otp/1.0"

    def log_message(self, *_a):  # senyap
        return

    def _send(self, code: int, body: bytes, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.startswith("/state"):
            self._send(200, json.dumps(otp_get()).encode())
        elif self.path in ("/", "/index.html"):
            self._send(200, OTP_PAGE.encode(), "text/html; charset=utf-8")
        else:
            self._send(404, b'{"error":"not found"}')

    def do_POST(self):
        if not self.path.startswith("/set"):
            self._send(404, b'{"error":"not found"}')
            return
        try:
            n = int(self.headers.get("Content-Length", "0") or 0)
            data = json.loads(self.rfile.read(n) or b"{}")
            code = re.sub(r"\D", "", str(data.get("code", "")))
            if code:
                otp_set(code, "manual", "diisi manual dari web")
            self._send(200, b'{"ok":true}')
        except Exception as exc:  # noqa: BLE001
            self._send(400, json.dumps({"error": str(exc)}).encode())


def start_otp_server(port: int = OTP_PORT_DEFAULT) -> ThreadingHTTPServer:
    srv = ThreadingHTTPServer(("127.0.0.1", port), OtpHandler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


# ---------------------------------------------------------------- mail fetcher

CODE_RE = re.compile(r"(?<!\d)(\d{4,8})(?!\d)")


def extract_code(text: str) -> str:
    """Ambil kode verifikasi dari teks email. Prioritas pola 'kode ... 123456'."""
    if not text:
        return ""
    flat = re.sub(r"<[^>]+>", " ", text)
    flat = re.sub(r"\s+", " ", flat)
    for pat in (
        r"(?:code|kode|otp|verification|verifikasi|security)[^\d]{0,60}(\d{6})",
        r"(\d{6})[^\d]{0,40}(?:code|kode|otp)",
    ):
        m = re.search(pat, flat, re.I)
        if m:
            return m.group(1)
    m = CODE_RE.search(flat)
    return m.group(1) if m else ""


class MailTmFetcher:
    """Pembaca kotak surat lewat API mail.tm (mailbox milik sendiri)."""

    BASE = "https://api.mail.tm"

    def __init__(self, address: str, password: str):
        self.address = address
        self.password = password
        self.token = ""

    def _req(self, method: str, path: str, data=None, token: str = ""):
        url = self.BASE + path
        headers = {"Accept": "application/json"}
        body = None
        if data is not None:
            body = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = "Bearer " + token
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=25) as r:
            raw = r.read()
        return json.loads(raw) if raw else {}

    def login(self) -> None:
        # akun mungkin sudah ada -> coba token dulu, kalau gagal baru buat
        try:
            tok = self._req("POST", "/token", {"address": self.address, "password": self.password})
        except Exception:
            self._req("POST", "/accounts", {"address": self.address, "password": self.password})
            tok = self._req("POST", "/token", {"address": self.address, "password": self.password})
        self.token = tok.get("token", "")
        if not self.token:
            raise RuntimeError("mail.tm: token tidak didapat")

    def latest_code(self, since_ts: float = 0.0, only_paypal: bool = True) -> str:
        msgs = self._req("GET", "/messages?page=1", token=self.token).get("hydra:member", [])
        for m in msgs[:12]:
            ts = 0.0
            try:
                ts = time.mktime(time.strptime(m.get("createdAt", "")[:19], "%Y-%m-%dT%H:%M:%S"))
            except Exception:
                ts = 0.0
            if since_ts and ts and ts < since_ts - 600:
                continue
            sender = json.dumps(m.get("from", {})).lower()
            subject = (m.get("subject") or "").lower()
            if only_paypal and "paypal" not in sender + subject:
                continue
            full = self._req("GET", "/messages/" + m["id"], token=self.token)
            text = " ".join(
                str(full.get(k) or "") for k in ("subject", "intro", "text")
            )
            for part in full.get("html") or []:
                text += " " + str(part)
            code = extract_code(text)
            if code:
                return code
        return ""


class TempFtFetcher:
    """Pembaca kotak surat temp.ftstoresz.com lewat API publiknya.

    Kotak surat bersifat publik: cukup alamat emailnya, tanpa login.
    Endpoint: GET /emails/<alamat>?limit=N  -> daftar email
              GET /inbox/<id>              -> isi lengkap satu email
    """

    BASE = "https://api-mail.ftstoresz.com"

    def __init__(self, address: str):
        self.address = address

    def _get(self, path: str):
        req = urllib.request.Request(
            self.BASE + path, headers={"Accept": "application/json", "User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=25) as r:
            raw = r.read()
        data = json.loads(raw) if raw else {}
        if not data.get("success"):
            raise RuntimeError("temp mail: %s" % str(data.get("error"))[:80])
        return data.get("result")

    def latest_code(self, since_ts: float = 0.0, only_paypal: bool = True) -> str:
        msgs = self._get("/emails/%s?limit=10" % urllib.parse.quote(self.address)) or []
        for m in msgs:
            ts = 0.0
            stamp = m.get("received_at") or m.get("created_at") or ""
            try:
                ts = time.mktime(time.strptime(str(stamp)[:19], "%Y-%m-%dT%H:%M:%S"))
            except Exception:
                ts = 0.0
            if since_ts and ts and ts < since_ts - 600:
                continue
            sender = (str(m.get("from_address") or "") + " " + str(m.get("subject") or "")).lower()
            if only_paypal and "paypal" not in sender:
                continue
            full = self._get("/inbox/" + str(m.get("id"))) or {}
            text = " ".join(
                str(full.get(k) or "") for k in ("subject", "from_address", "body", "text")
            )
            code = extract_code(text)
            if code:
                return code
        return ""


class ImapFetcher:
    """Pembaca kotak surat lewat IMAP (Gmail/Outlook/dll. dengan app password)."""

    def __init__(self, host: str, user: str, password: str, port: int = 993):
        self.host, self.user, self.password, self.port = host, user, password, port

    def latest_code(self, since_ts: float = 0.0, only_paypal: bool = True) -> str:
        m = imaplib.IMAP4_SSL(self.host, self.port)
        try:
            m.login(self.user, self.password)
            m.select("INBOX")
            typ, data = m.search(None, "ALL")
            if typ != "OK":
                return ""
            ids = data[0].split()[-15:]
            for uid in reversed(ids):
                typ, raw = m.fetch(uid, "(RFC822)")
                if typ != "OK" or not raw or not raw[0]:
                    continue
                msg = email.message_from_bytes(raw[0][1])
                subject = str(msg.get("Subject") or "")
                sender = str(msg.get("From") or "")
                if only_paypal and "paypal" not in (subject + sender).lower():
                    continue
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() in ("text/plain", "text/html"):
                            try:
                                body += part.get_payload(decode=True).decode(
                                    part.get_content_charset() or "utf-8", "ignore"
                                )
                            except Exception:
                                pass
                else:
                    try:
                        body = msg.get_payload(decode=True).decode(
                            msg.get_content_charset() or "utf-8", "ignore"
                        )
                    except Exception:
                        body = str(msg.get_payload())
                code = extract_code(subject + " " + body)
                if code:
                    return code
            return ""
        finally:
            try:
                m.logout()
            except Exception:
                pass


def build_fetcher():
    """Pilih fetcher sesuai .env. Return (callable, label) atau (None, '')."""
    kind = cfg("MAIL_PROVIDER").lower()
    if kind in ("tempft", "ftstoresz", "temp") or (not kind and cfg("TEMPMAIL_ADDRESS")):
        address = cfg("TEMPMAIL_ADDRESS")
        if not address:
            return None, ""
        return TempFtFetcher(address).latest_code, "temp:" + address
    if kind in ("mailtm", "mail.tm") or (not kind and cfg("MAILTM_ADDRESS")):
        address = cfg("MAILTM_ADDRESS")
        password = cfg("MAILTM_PASSWORD")
        if not address or not password:
            return None, ""
        f = MailTmFetcher(address, password)
        f.login()
        return f.latest_code, "mail.tm:" + address
    if kind == "imap" or (not kind and cfg("IMAP_HOST")):
        f = ImapFetcher(
            cfg("IMAP_HOST"),
            cfg("IMAP_USER"),
            cfg("IMAP_PASSWORD"),
            int(cfg("IMAP_PORT", "993") or 993),
        )
        return f.latest_code, "imap:" + cfg("IMAP_USER")
    return None, ""


def otp_poller(fetch, label: str, stop_evt: threading.Event, since_ts: float):
    """Loop latar: cek email tiap 5 detik, kirim kode ke store."""
    while not stop_evt.is_set():
        try:
            code = fetch(since_ts=since_ts)
            if code:
                st = otp_get()
                if code != st["code"]:
                    otp_set(code, label)
        except Exception as exc:  # noqa: BLE001
            with OTP_LOCK:
                OTP_STATE["status"] = "error baca email: %s" % str(exc)[:90]
        stop_evt.wait(5)


# ---------------------------------------------------------------- telegram


def telegram_send(text: str) -> bool:
    token = cfg("TELEGRAM_BOT_TOKEN")
    chat = cfg("TELEGRAM_CHAT_ID")
    if not token or not chat:
        return False
    url = "https://api.telegram.org/bot%s/sendMessage" % token
    payload = urllib.parse.urlencode(
        {"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": "true"}
    ).encode()
    try:
        with urllib.request.urlopen(url, data=payload, timeout=20) as r:
            return r.status == 200
    except Exception as exc:  # noqa: BLE001
        print("  ! telegram gagal: %s" % exc)
        return False


# ---------------------------------------------------------------- browser


def _log(msg: str) -> None:
    print(msg, flush=True)


def _shot(page, name: str) -> str:
    p = SHOT_DIR / ("%s_%s.png" % (time.strftime("%H%M%S"), name))
    try:
        page.screenshot(path=str(p), full_page=False)
        return str(p)
    except Exception:
        return ""


def wait_any(page, selectors, timeout_ms: int = 20000):
    """Tunggu salah satu selector muncul; return locator atau None."""
    deadline = time.time() + timeout_ms / 1000.0
    while time.time() < deadline:
        for sel in selectors:
            try:
                loc = page.locator(sel).first
                if loc.count() and loc.is_visible():
                    return loc
            except Exception:
                continue
        page.wait_for_timeout(400)
    return None


def body_text(page) -> str:
    try:
        return page.inner_text("body", timeout=4000)
    except Exception:
        return ""


def classify(text: str) -> tuple[str, str]:
    """Kembalikan (status, alasan)."""
    t = (text or "").lower()
    if not t:
        return "TIDAK DIKETAHUI", "halaman tidak terbaca"
    pending_hits = [
        "pending", "confirm your card", "confirm this card", "verify your card",
        "verification", "we need more information", "action required",
        "check your email", "check your bank", "4-digit code", "temporary hold",
        "review", "additional information",
    ]
    fail_hits = [
        "couldn't add", "could not add", "unable to add", "wasn't able to",
        "declined", "invalid", "incorrect", "not valid", "try again",
        "something went wrong", "not accepted", "expired", "doesn't match",
        "failed",
    ]
    ok_hits = [
        "card has been added", "card was added", "card added", "has been linked",
        "was linked", "successfully added", "successfully linked", "you're all set",
        "you are all set", "card is now linked",
    ]
    for h in ok_hits:
        if h in t:
            return "BERHASIL", "kartu tercantum di akun"
    for h in pending_hits:
        if h in t:
            return "PENDING", "butuh verifikasi lanjutan"
    for h in fail_hits:
        if h in t:
            return "GAGAL", "ditolak PayPal"
    return "TIDAK DIKETAHUI", "tidak ada penanda status yang dikenali"


SIGNIN_EMAIL = ["input#email", "input[name='login_email']", "input[type='email']"]
SIGNIN_NEXT = ["button#btnNext", "button:has-text('Next')", "[data-testid='next-button']"]
SIGNIN_PASS = ["input#password", "input[name='login_password']", "input[type='password']"]
SIGNIN_LOGIN = ["button#btnLogin", "button:has-text('Log In')", "button[type='submit']"]
OTP_INPUT = [
    "input#otpCode", "input[name='otpCode']", "input[autocomplete='one-time-code']",
    "input[inputmode='numeric']", "input[name*='otp' i]",
]
OTP_SUBMIT = ["button#btnNext", "button:has-text('Continue')", "button:has-text('Verify')", "button[type='submit']"]
CARD_NUM = [
    "input#cardnumber", "input[name='cardnumber']", "input[autocomplete='cc-number']",
    "input[name*='cardNumber' i]", "input[id*='card-number' i]",
]
CARD_EXP = [
    "input#cardExpiry", "input[name='cardExpiry']", "input[autocomplete='cc-exp']",
    "input[id*='expiry' i]", "input[name*='expiry' i]",
]
CARD_CVV = [
    "input#cardCvv", "input#cvv", "input[name='cardCvv']", "input[autocomplete='cc-csc']",
    "input[id*='cvv' i]", "input[name*='cvv' i]",
]
CARD_NAME = [
    "input#cardholderName", "input[name='cardholderName']", "input[autocomplete='cc-name']",
    "input[id*='nameOnCard' i]", "input[name*='nameOnCard' i]",
]
CARD_SUBMIT = [
    "button:has-text('Add Card')", "button:has-text('Link Card')", "button:has-text('Agree and Add Card')",
    "button:has-text('Continue')", "button[type='submit']",
]


@dataclass
class Creds:
    email: str
    password: str
    card: str
    exp: str
    cvv: str
    holder: str
    phone: str = ""
    address: dict = field(default_factory=dict)


def ask(prompt: str, default: str = "", secret: bool = False) -> str:
    if default:
        prompt = "%s [%s]: " % (prompt, default)
    else:
        prompt = prompt + ": "
    if secret:
        import getpass

        val = getpass.getpass(prompt)
    else:
        val = input(prompt)
    return val.strip() or default


def collect_creds() -> Creds:
    _log("\n── Data yang dibutuhkan ──")
    email_ = ask("Email PayPal", cfg("PAYPAL_EMAIL"))
    pw = ask("Password PayPal", cfg("PAYPAL_PASSWORD"), secret=True)
    _log("\n── Kartu ──")
    card = re.sub(r"\D", "", ask("Nomor kartu", cfg("CARD_NUMBER")))
    exp = ask("Kedaluwarsa (MM/YY atau MM/YYYY)", cfg("CARD_EXPIRY"))
    m = re.match(r"(\d{1,2})\s*[/\-\s]\s*(\d{2,4})", exp)
    if m:
        mm = int(m.group(1))
        yy = m.group(2)
        yy = yy if len(yy) == 2 else yy[2:]
        exp = "%02d/%s" % (mm, yy)
    cvv = re.sub(r"\D", "", ask("CVV", cfg("CARD_CVV"), secret=True))
    holder = ask("Nama di kartu", cfg("CARD_HOLDER"))
    phone = ask("Nomor HP akun (opsional)", cfg("PAYPAL_PHONE"))
    return Creds(email_, pw, card, exp, cvv, holder, phone)


def open_browser(headless: bool = False):
    from playwright.sync_api import sync_playwright

    pw = sync_playwright().start()
    args = [
        "--disable-blink-features=AutomationControlled",
        "--disable-features=IsolateOrigins,site-per-process",
        "--start-maximized",
    ]
    kwargs = dict(
        user_data_dir=str(PROFILE_DIR),
        headless=headless,
        viewport={"width": 1366, "height": 850},
        locale="en-US",
        timezone_id="Asia/Jakarta",
        args=args,
        accept_downloads=True,
    )
    try:
        ctx = pw.chromium.launch_persistent_context(channel="chrome", **kwargs)
    except Exception:
        ctx = pw.chromium.launch_persistent_context(**kwargs)
    pg = ctx.pages[0] if ctx.pages else ctx.new_page()
    pg.add_init_script(
        "Object.defineProperty(navigator,'webdriver',{get:()=>undefined});"
        "window.chrome={runtime:{}};"
        "Object.defineProperty(navigator,'languages',{get:()=>['en-US','en']});"
    )
    pg.set_default_timeout(20000)
    return pw, ctx, pg


def goto_signin(page):
    page.goto("https://www.paypal.com/signin", wait_until="domcontentloaded", timeout=70000)
    # beri waktu DataDome tampil
    page.wait_for_timeout(6000)


def has_ddc(page) -> bool:
    try:
        return any("ddc" in (f.url or "") for f in page.frames)
    except Exception:
        return False


def pause_for_captcha(page) -> None:
    if not has_ddc(page):
        return
    _log("\n  ⚠  Ada verifikasi keamanan (slider DataDome) di jendela browser.")
    _log("     Geser slider sampai lolos — halaman akan lanjut sendiri.")
    _log("     Kalau sudah kembali ke halaman login, tekan Enter di sini.")
    input("     [Enter setelah verifikasi selesai] ")


def do_login(page, creds: Creds) -> bool:
    _log("\n[1] Membuka halaman login…")
    goto_signin(page)
    pause_for_captcha(page)

    email_box = wait_any(page, SIGNIN_EMAIL, 25000)
    if not email_box:
        _shot(page, "no_email")
        _log("  ✗ Form email tidak muncul. Halaman: %s" % page.url)
        _log("    Teks: %s" % body_text(page)[:200].replace("\n", " | "))
        return False
    email_box.click()
    email_box.fill(creds.email)
    _log("  → email terisi")
    nxt = wait_any(page, SIGNIN_NEXT, 8000)
    (nxt or page.locator(SIGNIN_EMAIL[0])).click()
    page.wait_for_timeout(4000)

    pass_box = wait_any(page, SIGNIN_PASS, 20000)
    if not pass_box:
        _shot(page, "no_password")
        _log("  ✗ Halaman password tidak muncul. URL: %s" % page.url)
        _log("    Teks: %s" % body_text(page)[:200].replace("\n", " | "))
        return False
    pass_box.click()
    pass_box.fill(creds.password)
    _log("  → password terisi")
    btn = wait_any(page, SIGNIN_LOGIN, 8000)
    (btn or pass_box).click()
    _log("  → submit login")
    page.wait_for_timeout(7000)
    return True


def open_tempmail_tab(ctx, page):
    """Buka temp mail di tab baru supaya Yang Mulia bisa lihat kotaknya."""
    url = cfg("TEMPMAIL_URL", "https://temp.ftstoresz.com/")
    address = cfg("TEMPMAIL_ADDRESS")
    try:
        tab = ctx.new_page()
        tab.goto(url, wait_until="domcontentloaded", timeout=45000)
        if address:
            # situs ini menerima alamat lewat input "user@domain.com + Enter"
            box = wait_any(tab, ["input[placeholder*='@']", "input[type='text']"], 12000)
            if box:
                box.click()
                box.fill(address)
                box.press("Enter")
        tab.bring_to_front()
        _log("  → temp mail dibuka: %s" % url)
        return tab
    except Exception as exc:  # noqa: BLE001
        _log("  ! gagal buka temp mail: %s" % str(exc)[:90])
        return None


def otp_prompted(page) -> bool:
    """Deteksi halaman minta kode, walau selectornya beda-beda."""
    if wait_any(page, OTP_INPUT, 1500):
        return True
    t = body_text(page).lower()
    keys = ("check your email", "we sent", "enter the code", "6-digit", "six-digit",
            "security code", "verification code", "confirm your identity", "kode",
            "we emailed", "sent a code", "sent you a code")
    return any(k in t for k in keys)


def handle_otp(page, ctx, timeout: int) -> bool:
    """Kalau PayPal minta kode: buka temp mail, tarik kode, submit, lalu lanjut."""
    box = wait_any(page, OTP_INPUT, 12000)
    if not box and not otp_prompted(page):
        _log("\n[2] PayPal tidak meminta kode — langsung lanjut.")
        return True
    if not box:
        _log("\n[2] Halaman minta kode terdeteksi, menunggu kolom kode muncul…")
        box = wait_any(page, OTP_INPUT, 30000)
    if not box:
        _shot(page, "otp_no_input")
        _log("  ✗ Kolom kode tidak ditemukan. URL: %s" % page.url)
        _log("    Teks: %s" % body_text(page)[:220].replace("\n", " | "))
        return False

    _log("\n[2] PayPal meminta kode verifikasi.")
    tab = open_tempmail_tab(ctx, page)
    page.bring_to_front()

    fetchers = []
    try:
        fetch, label = build_fetcher()
        if fetch:
            fetchers.append((fetch, label))
    except Exception as exc:  # noqa: BLE001
        _log("  ! pembaca email gagal: %s" % str(exc)[:100])

    _log("  Menunggu kode masuk ke email…")
    started = time.time()
    code = ""
    for _ in range(max(3, timeout // 3)):
        for fetch, label in fetchers:
            try:
                code = fetch(since_ts=started - 120)
            except Exception as exc:  # noqa: BLE001
                _log("  ! %s: %s" % (label, str(exc)[:80]))
                code = ""
            if code:
                _log("  → kode %s didapat dari %s" % (code, label))
                otp_set(code, label)
                break
        if code:
            break
        time.sleep(3)

    if not code:
        web = "http://127.0.0.1:%d/" % int(cfg("OTP_PORT", str(OTP_PORT_DEFAULT)))
        _log("  Kode belum terdeteksi otomatis.")
        _log("  Buka %s atau temp mail di browser, lalu masukkan kode di sini." % web)
        code = otp_wait(timeout=max(30, timeout - int(time.time() - started)), min_ts=started - 5) or ask("  Kode", "")

    if not code:
        _log("  ✗ Tanpa kode, login tidak bisa lanjut.")
        return False

    page.bring_to_front()
    box.click()
    box.fill("")
    for ch in code:
        box.type(ch, delay=60)
    sub = wait_any(page, OTP_SUBMIT, 8000)
    (sub or box).click()
    _log("  → kode dikirim, menunggu halaman akun…")
    page.wait_for_timeout(9000)
    return True


def go_to_home(page) -> None:
    """Masuk ke beranda akun dulu, seperti alur manual."""
    _log("\n[3] Membuka beranda akun…")
    for url in ("https://www.paypal.com/myaccount/home",
                "https://www.paypal.com/myaccount/summary"):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)
            if "log in" not in body_text(page).lower()[:400]:
                _log("  → %s" % url)
                return
        except Exception:
            continue
    _log("  ! beranda tidak terkonfirmasi, lanjut saja.")


def go_to_cards(page) -> bool:
    _log("\n[4] Buka menu Kartu…")
    for url in (
        "https://www.paypal.com/myaccount/money/cards",
        "https://www.paypal.com/myaccount/wallet",
        "https://www.paypal.com/myaccount/home",
    ):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(6000)
            t = body_text(page).lower()
            if "log in" in t and "password" in t:
                continue
            if page.locator("text=/card/i").count() > 0:
                _log("  → %s" % url)
                return True
        except Exception:
            continue
    _shot(page, "no_cards")
    _log("  ✗ Halaman kartu tidak terbuka. URL: %s" % page.url)
    return False


def open_add_card(page) -> bool:
    link = wait_any(
        page,
        [
            "a:has-text('Link a card')",
            "button:has-text('Link a card')",
            "a:has-text('Add a card')",
            "button:has-text('Add a card')",
            "a:has-text('Add card')",
            "button:has-text('Add card')",
        ],
        12000,
    )
    if link:
        link.click()
        page.wait_for_timeout(5000)
        return True
    for url in (
        "https://www.paypal.com/myaccount/money/cards/add",
        "https://www.paypal.com/myaccount/wallet/add-card",
    ):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
            page.wait_for_timeout(4000)
            if wait_any(page, CARD_NUM, 6000):
                return True
        except Exception:
            continue
    _shot(page, "no_addcard")
    return False


def fill_field(page, selectors, value: str, label: str) -> bool:
    loc = wait_any(page, selectors, 12000)
    if not loc:
        _log("  ! field %s tidak ditemukan" % label)
        return False
    try:
        loc.click()
        loc.fill("")
        for ch in value:  # ketik per karakter, lebih manusiawi
            loc.type(ch, delay=40)
        _log("  → %s terisi" % label)
        return True
    except Exception as exc:  # noqa: BLE001
        _log("  ! gagal isi %s: %s" % (label, str(exc)[:80]))
        return False


def submit_card(page) -> str:
    btn = None
    for sel in CARD_SUBMIT:
        try:
            loc = page.locator(sel).first
            if loc.count() and loc.is_visible():
                txt = (loc.inner_text() or "").lower()
                if "add" in txt or "link" in txt:
                    btn = loc
                    break
                btn = btn or loc
        except Exception:
            continue
    if not btn:
        _log("  ! tombol submit tidak ketemu")
        _shot(page, "no_submit")
        return ""
    btn.click()
    _log("  → menekan tombol simpan kartu")
    page.wait_for_timeout(12000)
    _shot(page, "after_submit")
    return body_text(page)


def run(args) -> int:
    load_env()
    port = int(cfg("OTP_PORT", str(OTP_PORT_DEFAULT)))
    srv = None
    if args.otp_only:
        srv = start_otp_server(port)
        _log("Web kode aktif: http://127.0.0.1:%d/" % port)
        _log("Ctrl+C untuk berhenti.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            srv.shutdown()
            return 0

    creds = collect_creds()
    if not (creds.email and creds.password):
        _log("Email/password kosong — batal.")
        return 2
    if not (creds.card and creds.cvv and creds.exp):
        _log("Data kartu belum lengkap — batal.")
        return 2

    srv = start_otp_server(port)
    _log("\nWeb kode: http://127.0.0.1:%d/" % port)

    stop_evt = threading.Event()
    fetch, label = (None, "")
    try:
        fetch, label = build_fetcher()
    except Exception as exc:  # noqa: BLE001
        _log("  ! pembaca email gagal init: %s" % str(exc)[:120])
    if fetch:
        _log("  Sumber email: %s (cek tiap 5 detik)" % label)
        threading.Thread(
            target=otp_poller,
            args=(fetch, label, stop_evt, time.time() - 120),
            daemon=True,
        ).start()
    else:
        _log("  Pembaca email belum dikonfigurasi — kode diisi manual lewat web/terminal.")

    status, reason = "GAGAL", "tidak dijalankan"
    detail = ""
    pw = ctx = page = None
    try:
        pw, ctx, page = open_browser(headless=args.headless)
        if not do_login(page, creds):
            status, reason, detail = "GAGAL", "login tidak selesai", "form login tidak muncul"
            raise SystemExit(0)
        if not handle_otp(page, ctx, args.otp_timeout):
            status, reason, detail = "GAGAL", "verifikasi kode gagal", "kode tidak masuk"
            raise SystemExit(0)

        go_to_home(page)
        if not go_to_cards(page):
            status, reason, detail = "GAGAL", "halaman kartu tidak terbuka", page.url
            raise SystemExit(0)
        if not open_add_card(page):
            status, reason, detail = "GAGAL", "form tambah kartu tidak terbuka", page.url
            raise SystemExit(0)

        _log("\n[5] Mengisi data kartu…")
        ok_num = fill_field(page, CARD_NUM, creds.card, "nomor kartu")
        fill_field(page, CARD_EXP, creds.exp, "kedaluwarsa")
        fill_field(page, CARD_CVV, creds.cvv, "CVV")
        if not ok_num:
            status, reason, detail = "GAGAL", "field kartu tidak ditemukan", page.url
            raise SystemExit(0)
        fill_field(page, CARD_NAME, creds.holder, "nama pemegang kartu")

        if args.dry_run:
            status, reason = "PENDING", "dry-run: form terisi, belum disubmit"
            _shot(page, "dryrun")
            _log("\n[5] Dry-run selesai — cek isian di jendela browser.")
        else:
            text = submit_card(page)
            if not text:
                text = body_text(page)
            status, reason = classify(text)
            detail = re.sub(r"\s+", " ", text)[:280]
            _log("\n[5] Status: %s — %s" % (status, reason))
            _shot(page, "final_" + status.lower())
        if args.keep:
            _log("  Jendela dibiarkan terbuka %ds untuk cek manual." % args.keep)
            page.wait_for_timeout(args.keep * 1000)
    except SystemExit:
        pass
    except Exception as exc:  # noqa: BLE001
        status, reason, detail = "GAGAL", "error tak terduga", str(exc)[:280]
        _log("\n✗ Error: %s" % exc)
    finally:
        stop_evt.set()
        tail = creds.card[-4:] if creds.card else "----"
        lines = [
            "<b>PayPal Add Card</b>",
            "Akun: <code>%s</code>" % (creds.email or "-"),
            "Kartu: <code>**** %s</code>" % tail,
            "Status: <b>%s</b>" % status,
            "Catatan: %s" % reason,
        ]
        if detail:
            lines.append("<i>%s</i>" % detail[:200])
        msg = "\n".join(lines)
        if telegram_send(msg):
            _log("  → hasil dikirim ke Telegram")
        print("\n" + msg.replace("<b>", "").replace("</b>", "").replace("<code>", "")
              .replace("</code>", "").replace("<i>", "").replace("</i>", ""))
        try:
            if ctx:
                ctx.close()
            if pw:
                pw.stop()
        except Exception:
            pass
        if srv:
            srv.shutdown()
    return 0 if status == "BERHASIL" else (1 if status == "GAGAL" else 0)


# ---------------------------------------------------------------- selftest


def selftest() -> int:
    ok = True
    _log("── Selftest ──")

    # 1. ekstraksi kode
    samples = [
        ("Your PayPal verification code is 481920. It expires in 10 minutes.", "481920"),
        ("Kode keamanan PayPal Anda: 735102", "735102"),
        ("<p>Enter this code <b>204871</b> to continue</p>", "204871"),
        ("No code here at all", ""),
    ]
    for text, want in samples:
        got = extract_code(text)
        flag = "OK " if got == want else "FAIL"
        if got != want:
            ok = False
        _log("  [%s] extract_code(%r) -> %r (harap %r)" % (flag, text[:38], got, want))

    # 2. klasifikasi status
    cases = [
        ("Your card has been added to your wallet.", "BERHASIL"),
        ("We need more information. Please confirm your card.", "PENDING"),
        ("Sorry, that card was declined by the issuer.", "GAGAL"),
        ("", "TIDAK DIKETAHUI"),
    ]
    for text, want in cases:
        got, _why = classify(text)
        flag = "OK " if got == want else "FAIL"
        if got != want:
            ok = False
        _log("  [%s] classify(%r) -> %s" % (flag, text[:40], got))

    # 3. web OTP: set + baca via HTTP
    srv = start_otp_server(int(cfg("OTP_PORT", str(OTP_PORT_DEFAULT))))
    port = srv.server_address[1]
    otp_set("123456", "selftest")
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/state" % port, timeout=5) as r:
            st = json.loads(r.read())
        _log("  [%s] /state code=%s source=%s" % ("OK " if st["code"] == "123456" else "FAIL",
                                                  st["code"], st["source"]))
        if st["code"] != "123456":
            ok = False
        req = urllib.request.Request(
            "http://127.0.0.1:%d/set" % port,
            data=json.dumps({"code": "999111"}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=5).read()
        _log("  [%s] POST /set -> code=%s" % ("OK " if otp_get()["code"] == "999111" else "FAIL",
                                              otp_get()["code"]))
        if otp_get()["code"] != "999111":
            ok = False
        with urllib.request.urlopen("http://127.0.0.1:%d/" % port, timeout=5) as r:
            html = r.read().decode()
        _log("  [%s] GET / halaman %d bytes" % ("OK " if "Kode Verifikasi" in html else "FAIL", len(html)))
        if "Kode Verifikasi" not in html:
            ok = False
    except Exception as exc:  # noqa: BLE001
        _log("  [FAIL] web OTP: %s" % exc)
        ok = False
    finally:
        srv.shutdown()

    # 4. telegram config
    has_tg = bool(cfg("TELEGRAM_BOT_TOKEN") and cfg("TELEGRAM_CHAT_ID"))
    _log("  [info] telegram: %s" % ("terkonfigurasi" if has_tg else "belum diisi (.env)"))

    # 5. playwright siap
    try:
        import playwright  # noqa: F401
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            v = b.version
            b.close()
        _log("  [OK ] chromium %s" % v)
    except Exception as exc:  # noqa: BLE001
        _log("  [FAIL] playwright: %s" % exc)
        ok = False

    _log("\nHasil: %s" % ("SEMUA LOLOS" if ok else "ADA YANG GAGAL"))
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Tambah kartu ke akun PayPal pribadi")
    ap.add_argument("--headless", action="store_true", help="jalankan tanpa jendela (kemungkinan diblok DataDome)")
    ap.add_argument("--otp-only", action="store_true", help="hanya jalankan web kode")
    ap.add_argument("--selftest", action="store_true", help="tes komponen internal")
    ap.add_argument("--keep", type=int, default=0, help="biarkan browser terbuka N detik setelah selesai")
    ap.add_argument("--otp-timeout", type=int, default=240, help="detik menunggu kode email")
    ap.add_argument("--dry-run", action="store_true", help="isi form tanpa submit")
    args = ap.parse_args(argv)
    if args.selftest:
        return selftest()
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
