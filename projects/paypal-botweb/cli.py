#!/usr/bin/env python3
"""CLI laptop: tambah kartu PayPal, OTP diisi manual.

Alur per akun:
  1. Telegram Web dibuka, email dikirim ke @temptcode_bot, tunggu bot bilang
     "menunggu informasi alamat email" (artinya bot siap menangkap kode)
  2. Buka paypal.com, isi email + password
  3. Pilih verifikasi "Get an email"
  4. Browser DIBIARKAN TERBUKA. Kamu paste kode di halaman PayPal sendiri.
     Tool cuma menunggu sampai halaman berpindah ke beranda akun.
  5. Masuk menu Kartu → Tambah kartu → isi CC/exp/CVV → simpan
  6. Status ditulis di terminal; di akhir ada rekap akun mana yang berhasil.

Jalankan:  python cli.py
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "engine"
sys.path.insert(0, str(ENGINE))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(ROOT / ".env")

from patchright.sync_api import sync_playwright  # noqa: E402

from config import SHOTS_DIR, TEMTCODE_URL, PAYPAL_SIGNIN  # noqa: E402
from core import humanize  # noqa: E402
from core.browser import STEALTH_JS, USER_AGENT  # noqa: E402
from core.logger import log  # noqa: E402
from flows import card as flow_card  # noqa: E402
from flows import login as flow_login  # noqa: E402
from flows import verify as flow_verify  # noqa: E402
from flows.code_bot import (BotError, open_bot, open_web,
                            send as bot_send)  # noqa: E402
from flows.common import body_text, shot  # noqa: E402

TG_PROFILE = ROOT / "data" / "tg_profile"
WORDLIST_DEFAULT = ROOT / "wordlist.txt"
REPORT_DIR = ROOT / "logs"

READY_MARKERS = (
    "menunggu informasi alamat email",
    "menunggu alamat email",
    "waiting for the email address",
)
HOME_URL_HINTS = ("/myaccount/summary", "/myaccount/home", "/myaccount/")

# ---------------------------------------------------------------- tampilan


class T:
    """Warna terminal sederhana (aman di Windows 10+ dan Linux)."""

    R = "\033[0m"
    B = "\033[1m"
    DIM = "\033[2m"
    GREEN = "\033[92m"
    RED = "\033[91m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    CYAN = "\033[96m"


def say(msg: str, color: str = "") -> None:
    print(f"{color}{msg}{T.R}", flush=True)


def rule(char: str = "─", n: int = 62) -> None:
    say(char * n, T.DIM)


def header(text: str) -> None:
    print()
    say(f" {text}", T.B + T.CYAN)
    rule()


# ---------------------------------------------------------------- data akun


@dataclass
class Akun:
    email: str
    password: str
    number: str
    exp: str
    cvv: str
    holder: str = ""
    status: str = "menunggu"
    reason: str = ""
    done_at: str = ""

    @property
    def card_mask(self) -> str:
        digits = "".join(ch for ch in self.number if ch.isdigit())
        return f"****{digits[-4:]}" if len(digits) >= 4 else "****"


FENCE_RE = re.compile(r"^\s*[-=_*~#]{3,}\s*$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[A-Za-z]{2,}$")
EXP_RE = re.compile(r"^\d{1,2}\s*/\s*\d{2,4}$")


def _tokens(line: str) -> list[str]:
    raw = line.strip()
    for sep in ("|", "\t", ",", ";", "  "):
        if sep in raw:
            return [t.strip() for t in raw.split(sep) if t.strip()]
    return [t for t in raw.split() if t]


def parse_card_line(line: str) -> dict | None:
    """Baca satu baris data kartu: password|cc|exp|cvv  atau  cc|exp|cvv."""
    toks = _tokens(line)
    if not toks:
        return None
    number = exp = cvv = password = holder = ""
    sisa: list[str] = []
    for tok in toks:
        digits = "".join(ch for ch in tok if ch.isdigit())
        if not number and len(digits) >= 13:
            number = digits
        elif not exp and EXP_RE.match(tok.replace(" ", "")):
            exp = tok.replace(" ", "")
        elif not cvv and digits and len(digits) in (3, 4) and not any(c in tok for c in "/-"):
            cvv = digits
        else:
            sisa.append(tok)
    if not number:
        return None
    if sisa:
        password = sisa[0]
    if len(sisa) > 1:
        holder = sisa[1]
    return {"password": password, "number": number, "exp": exp or "12/29",
            "cvv": cvv or "123", "holder": holder}


def load_wordlist(path: Path) -> list[Akun]:
    """Dua format didukung.

    1) Blok (disarankan):
           email1@gmail.com
           email2@gmail.com
           ---
           password1|4111111111111111|12/29|123
           password2|5555444433332222|01/28|456

    2) Satu baris per akun:
           email|password|cc|exp|cvv
    """
    if not path.exists():
        say(f"File wordlist tidak ada: {path}", T.RED)
        return []

    lines = path.read_text(encoding="utf-8").splitlines()
    emails: list[str] = []
    cards: list[dict] = []
    combined: list[Akun] = []

    for line in lines:
        if FENCE_RE.match(line) or line.strip().startswith("#"):
            continue
        raw = line.strip()
        if not raw:
            continue
        toks = _tokens(raw)
        berisi_email = [t for t in toks if EMAIL_RE.match(t)]
        if toks and toks[0] and EMAIL_RE.match(toks[0]):
            if len(toks) >= 5:
                # format gabungan lama
                holder = toks[5] if len(toks) > 5 else ""
                combined.append(Akun(email=toks[0], password=toks[1], number=toks[2],
                                     exp=toks[3], cvv=toks[4], holder=holder))
            else:
                emails.append(toks[0])
            continue
        if berisi_email:
            emails.extend(berisi_email)
            continue
        card = parse_card_line(raw)
        if card is not None:
            cards.append(card)

    hasil: list[Akun] = []
    if combined and not cards:
        hasil = combined
    elif emails:
        if not cards:
            say("Blok kartu belum ada — tambahkan setelah pagar (---).", T.YELLOW)
            return []
        if len(cards) != len(emails):
            say(f"Jumlah tidak cocok: {len(emails)} email vs {len(cards)} data kartu.", T.YELLOW)
            n = min(len(emails), len(cards))
            say(f"  Hanya {n} pasangan pertama yang dipakai.", T.DIM)
        else:
            n = len(emails)
        for i in range(min(len(emails), len(cards))):
            c = cards[i]
            hasil.append(Akun(email=emails[i], password=c["password"], number=c["number"],
                              exp=c["exp"], cvv=c["cvv"], holder=c["holder"]))
    else:
        say("Tidak ada email yang terbaca di file itu.", T.YELLOW)
    return hasil


def tanya_manual() -> list[Akun]:
    header("MODE MANUAL")
    email = input("  Email PayPal      : ").strip()
    password = input("  Password          : ").strip()
    number = input("  Nomor kartu       : ").strip()
    exp = input("  Exp (MM/YY)       : ").strip()
    cvv = input("  CVV               : ").strip()
    holder = input("  Nama di kartu (opsional): ").strip()
    if not (email and password and number and exp and cvv):
        say("Data belum lengkap.", T.RED)
        return []
    return [Akun(email=email, password=password, number=number, exp=exp, cvv=cvv, holder=holder)]


def pilih_mode(args: argparse.Namespace) -> list[Akun]:
    if args.mode == "manual":
        return tanya_manual()
    if args.mode == "wordlist":
        path = Path(args.file).expanduser() if args.file else WORDLIST_DEFAULT
        akun = load_wordlist(path)
        if akun:
            say(f"  {len(akun)} akun dibaca dari {path.name}", T.GREEN)
        return akun

    header("Mau pakai cara apa?")
    say("  1) Manual   — isi satu akun sekarang")
    say("  2) Wordlist — banyak akun sekaligus dari akun.txt")
    pilih = input("\n  Pilih 1/2 : ").strip()
    if pilih == "2":
        path = Path(args.file).expanduser() if args.file else WORDLIST_DEFAULT
        akun = load_wordlist(path)
        if akun:
            say(f"  {len(akun)} akun dibaca dari {path.name}", T.GREEN)
        return akun
    return tanya_manual()


# ---------------------------------------------------------------- telegram


def buka_telegram(pw, run_id: str):
    """Buka Telegram Web dengan profil permanen supaya login cukup sekali."""
    log("cli", "bukti Telegram Web")
    kw = dict(
        user_data_dir=str(TG_PROFILE),
        headless=False,
        viewport={"width": 1200, "height": 800},
        locale="id-ID",
        args=["--disable-blink-features=AutomationControlled"],
    )
    try:
        ctx = pw.chromium.launch_persistent_context(channel="chrome", **kw)
    except Exception:  # noqa: BLE001
        ctx = pw.chromium.launch_persistent_context(**kw)
    ctx.add_init_script(STEALTH_JS)
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    try:
        open_web(page, run_id)
    except BotError:
        # profil belum login: minta user scan QR sekali di jendela yang terbuka
        say("\n  ┌─ TELEGRAM BELUM LOGIN ─────────────────────────────┐", T.YELLOW)
        say("  │ Jendela Telegram Web sudah terbuka.              │", T.YELLOW)
        say("  │ Scan QR di halaman itu pakai HP kamu             │", T.YELLOW)
        say("  │ (Telegram → Settings → Devices → Link Desktop).  │", T.YELLOW)
        say("  │ Setelah masuk, kembali ke sini dan tekan Enter.  │", T.YELLOW)
        say("  └──────────────────────────────────────────────────┘\n", T.YELLOW)
        input("  Tekan Enter setelah berhasil login… ")
        open_web(page, run_id)
    open_bot(page, run_id)
    return ctx, page


def minta_bot_siap(page, email: str, run_id: str, timeout: int = 90) -> bool:
    """Kirim email ke bot, tunggu balasan 'menunggu informasi alamat email'."""
    bot_send(page, email)
    deadline = time.time() + timeout
    while time.time() < deadline:
        low = body_text(page).lower()
        if any(m in low for m in READY_MARKERS):
            return True
        page.wait_for_timeout(1500)
    shot(page, run_id, "bot_not_ready")
    return False


# ---------------------------------------------------------------- browser


def buka_paypal(pw, headless: bool):
    args = [
        "--disable-blink-features=AutomationControlled",
        "--disable-features=IsolateOrigins,site-per-process",
        "--no-first-run",
        "--no-default-browser-check",
    ]
    try:
        browser = pw.chromium.launch(channel="chrome", headless=headless, args=args)
    except Exception:  # noqa: BLE001
        browser = pw.chromium.launch(headless=headless, args=args)
    ctx = browser.new_context(
        viewport={"width": random.randint(1366, 1600), "height": random.randint(768, 950)},
        locale="id-ID",
        timezone_id="Asia/Jakarta",
        user_agent=USER_AGENT,
    )
    ctx.add_init_script(STEALTH_JS)
    page = ctx.new_page()
    return browser, ctx, page


def tunggu_kode_manual(page, akun: Akun, run_id: str, timeout: int) -> bool:
    """Tunggu user paste kode sendiri di PayPal sampai beranda akun terbuka."""
    header(f"KODE DIMINTA — {akun.email}")
    say("  ➜ Backlink: halaman PayPal sudah meminta kode.", T.YELLOW)
    say("  ➜ Ambil kode dari Telegram (@temptcode_bot), lalu PASTE di halaman PayPal.", T.YELLOW)
    say("  ➜ JANGAN tutup jendela browser. Tool menunggu otomatis.", T.DIM)
    say(f"  ➜ Batas tunggu: {timeout // 60} menit.\n", T.DIM)

    deadline = time.time() + timeout
    tick = 0
    while time.time() < deadline:
        url = page.url or ""
        if any(h in url for h in HOME_URL_HINTS):
            say("  ✔ Beranda akun terbuka, lanjut.", T.GREEN)
            return True
        if not flow_verify.is_verify_page(page) and not flow_verify.is_choose_page(page):
            # halaman berubah (mungkin sukses / error lain) — beri kesempatan cek URL
            page.wait_for_timeout(2000)
            if any(h in (page.url or "") for h in HOME_URL_HINTS):
                say("  ✔ Beranda akun terbuka, lanjut.", T.GREEN)
                return True
            txt = body_text(page).lower()
            if "wrong code" in txt or "kode salah" in txt or "incorrect" in txt:
                say("  ✖ Kode ditolak PayPal.", T.RED)
                shot(page, run_id, "kode_salah")
                return False
        page.wait_for_timeout(3000)
        tick += 1
        if tick % 20 == 0:
            sisa = int(deadline - time.time())
            say(f"  … masih menunggu kode ({sisa}s)", T.DIM)
    shot(page, run_id, "kode_timeout")
    return False


# ---------------------------------------------------------------- satu akun


def proses_akun(pw, akun: Akun, args, index: int, total: int) -> Akun:
    run_id = f"{datetime.now():%H%M%S}-{index}"
    header(f"AKUN {index}/{total} — {akun.email}")

    tg_ctx = None
    browser = ctx = page = None
    try:
        # 1. bot disiapkan lebih dulu: email dikirim sebelum PayPal dibuka
        say("  [1/5] Menyiapkan bot Telegram…", T.BLUE)
        try:
            tg_ctx, tg_page = buka_telegram(pw, run_id)
            if not minta_bot_siap(tg_page, akun.email, run_id, timeout=args.bot_timeout):
                akun.status, akun.reason = "GAGAL", "bot tidak membalas 'menunggu informasi alamat email'"
                return akun
            say("  ✔ Bot siap menangkap kode", T.GREEN)
        except Exception as exc:  # noqa: BLE001
            akun.status, akun.reason = "GAGAL", f"Telegram tidak siap: {exc}"
            say(f"  ✖ {akun.reason}", T.RED)
            return akun

        # 2. PayPal dibuka, kredensial diisi
        say("  [2/5] Membuka PayPal & mengisi kredensial…", T.BLUE)
        browser, ctx, page = buka_paypal(pw, args.headless)
        flow_login.open_signin(page, run_id)
        flow_login.fill_email(page, akun.email)
        flow_login.fill_password(page, akun.password)
        akun.status = "login"

        # 3. pilih verifikasi via email
        say("  [3/5] Memilih verifikasi 'Get an email'…", T.BLUE)
        if flow_verify.is_choose_page(page):
            if not flow_verify.choose_email_option(page, run_id):
                akun.status, akun.reason = "GAGAL", "opsi 'Get an email' tidak ditemukan"
                return akun
        else:
            say("  · halaman verifikasi langsung (tanpa pilihan metode)", T.DIM)
        page.wait_for_timeout(2000)

        # 4. tunggu kode di-paste manual
        akun.status = "menunggu kode"
        if not tunggu_kode_manual(page, akun, run_id, timeout=args.code_timeout):
            akun.status, akun.reason = "GAGAL", "kode tidak selesai / tidak di-paste"
            return akun
        akun.status = "terverifikasi"

        # 5. tambah kartu
        say("  [4/5] Masuk menu Kartu → Tambah kartu…", T.BLUE)
        data_kartu = {
            "number": akun.number,
            "exp": akun.exp,
            "cvv": akun.cvv,
            "holder": akun.holder,
        }
        say("  [5/5] Mengisi data kartu & menyimpan…", T.BLUE)
        status, reason = flow_card.run(page, data_kartu, run_id)
        akun.status = "BERHASIL" if status == "SUCCESS" else status
        akun.reason = reason
        akun.done_at = f"{datetime.now():%H:%M:%S}"
        return akun
    except Exception as exc:  # noqa: BLE001
        akun.status, akun.reason = "GAGAL", f"{type(exc).__name__}: {exc}"
        if page is not None:
            shot(page, run_id, "cli_error")
        return akun
    finally:
        for obj in (ctx, browser):
            try:
                if obj is not None:
                    obj.close()
            except Exception:  # noqa: BLE001
                pass
        if args.keep_telegram:
            if tg_ctx is not None:
                say("  · Telegram dibiarkan terbuka (--keep-telegram)", T.DIM)
        else:
            try:
                if tg_ctx is not None:
                    tg_ctx.close()
            except Exception:  # noqa: BLE001
                pass


# ---------------------------------------------------------------- rekap


def tulis_rekap(akun: list[Akun]) -> Path:
    REPORT_DIR.mkdir(exist_ok=True)
    path = REPORT_DIR / f"rekap-{datetime.now():%Y%m%d-%H%M%S}.txt"
    lines = [f"Rekap {datetime.now():%Y-%m-%d %H:%M:%S}", ""]
    for a in akun:
        lines.append(f"{a.status:<10} {a.email}  ({a.card_mask})  {a.reason}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def tampilkan_rekap(akun: list[Akun]) -> None:
    ok = [a for a in akun if a.status == "BERHASIL"]
    gagal = [a for a in akun if a.status != "BERHASIL"]
    header("REKAP")
    if ok:
        say(f"  BERHASIL ({len(ok)}):", T.GREEN)
        for a in ok:
            say(f"    ✔ {a.email}", T.GREEN)
    if gagal:
        say(f"\n  TIDAK BERHASIL ({len(gagal)}):", T.RED)
        for a in gagal:
            say(f"    ✖ {a.email} — {a.status}: {a.reason}", T.RED)
    say("")
    rule()


# ---------------------------------------------------------------- main


def main() -> int:
    ap = argparse.ArgumentParser(description="Tambah kartu PayPal (OTP manual)")
    ap.add_argument("--mode", choices=["manual", "wordlist"], help="lewati menu pilihan")
    ap.add_argument("--file", help="file wordlist (default akun.txt)")
    ap.add_argument("--headless", action="store_true", help="browser tanpa jendela (tidak disarankan)")
    ap.add_argument("--code-timeout", type=int, default=900, help="batas tunggu paste kode (detik)")
    ap.add_argument("--bot-timeout", type=int, default=90, help="batas tunggu balasan bot (detik)")
    ap.add_argument("--keep-telegram", action="store_true", help="jangan tutup jendela Telegram")
    args = ap.parse_args()

    say(r"""
  ____              _   _       __
 |  _ \ __ _ _   _ | | | | ___ / /
 | |_) / _` | | | || |_| |/ _ \ |
 |  __/ (_| | |_| ||  _  |  __/ |
 |_|   \__,_|\__, ||_| |_|\___|_|
             |___/   tambah kartu PayPal
""", T.CYAN)

    akun = pilih_mode(args)
    if not akun:
        say("Tidak ada data akun. Keluar.", T.YELLOW)
        return 1

    say(f"\n  {len(akun)} akun akan diproses satu per satu.", T.B)
    if args.mode is None:
        input("  Tekan Enter untuk mulai… ")

    ok = 0
    with sync_playwright() as pw:
        for i, a in enumerate(akun, start=1):
            proses_akun(pw, a, args, i, len(akun))
            warna = T.GREEN if a.status == "BERHASIL" else T.RED
            say(f"  → {a.email}: {a.status} {a.reason}", warna)
            if a.status == "BERHASIL":
                ok += 1
            if i < len(akun):
                delay = random.uniform(8, 18)
                say(f"  jeda {delay:.0f}s sebelum akun berikutnya…", T.DIM)
                time.sleep(delay)

    tampilkan_rekap(akun)
    path = tulis_rekap(akun)
    say(f"  Rekap disimpan: {path}", T.DIM)
    say(f"  Selesai: {ok}/{len(akun)} berhasil.", T.B if ok else T.YELLOW)
    return 0 if ok else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("\nDihentikan (Ctrl+C).")
        raise SystemExit(130)
