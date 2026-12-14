"""Bot Telegram temp-mail: bikin alamat, cek inbox, kirim HANYA kode OTP.

Alur: /new -> bot bikin alamat acak dari domain resmi -> bot pantau inbox tiap
5 detik -> begitu ada mail berisi kode, kode dikirim balik ke chat. Mail tanpa
kode cukup dicatat "mail masuk, tanpa kode". /hapus menghapus alamat + semua
mail-nya dari server.

Jalankan: python3 bot.py  (token dari env TELEGRAM_BOT_TOKEN atau file .env)
"""
from __future__ import annotations

import asyncio
import html
import json
import logging
import os
import random
import re
import time
from pathlib import Path

from telegram import BotCommand, InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import NetworkError, TimedOut
from telegram.ext import (
    AIORateLimiter,
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from tempmail import TempMail, age_seconds, extract_code, is_email, strip_html

BASE_DIR = Path(__file__).resolve().parent
POLL_INTERVAL = 5.0
WATCH_TIMEOUT = 15 * 60
SKIP_OLDER_THAN = 120
MAX_ADDRESSES = 5
MAX_MAIL_PER_ADDRESS = 50

log = logging.getLogger("tempmail-bot")


def load_env() -> None:
    env_file = BASE_DIR / ".env"
    if not env_file.exists():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


class Address:
    """Satu alamat milik satu chat, plus status pantauannya."""

    def __init__(self, chat_id: int, email: str) -> None:
        self.chat_id = chat_id
        self.email = email
        self.created = time.time()
        self.seen: set[str] = set()
        self.found: list[str] = []
        self.mails: list[dict] = []
        self.panel_id: int | None = None
        self.task: asyncio.Task | None = None
        self.cancelled = False


class Bot:
    def __init__(self, token: str) -> None:
        self.app = (
            Application.builder()
            .token(token)
            .connect_timeout(20)
            .read_timeout(20)
            .write_timeout(20)
            .pool_timeout(10)
            .get_updates_connect_timeout(20)
            .get_updates_read_timeout(40)
            .rate_limiter(AIORateLimiter())
            .build()
        )
        self.api = TempMail()
        self.book: dict[int, list[Address]] = {}
        self.names: list[str] = []
        self.domains: list[str] = []

        self.app.add_handler(CommandHandler(["start", "help"], self.cmd_start))
        self.app.add_handler(CommandHandler("new", self.cmd_new))
        self.app.add_handler(CommandHandler("list", self.cmd_list))
        self.app.add_handler(CommandHandler("hapus", self.cmd_delete))
        self.app.add_handler(CommandHandler("stop", self.cmd_stop))
        self.app.add_handler(CallbackQueryHandler(self.on_button))
        self.app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.on_text))
        self.app.post_init = self.post_init
        self.app.post_shutdown = self.post_shutdown

    # ---------- lifecycle ----------
    async def post_init(self, app: Application) -> None:
        await app.bot.set_my_commands(
            [
                BotCommand("new", "Buat alamat temp-mail baru"),
                BotCommand("list", "Daftar alamat aktif"),
                BotCommand("hapus", "Hapus alamat + semua mail"),
                BotCommand("stop", "Hentikan pantauan"),
                BotCommand("start", "Cara pakai"),
            ]
        )
        try:
            self.domains = await self.api.domains()
        except Exception as exc:
            log.warning("gagal ambil domain: %s", exc)
        try:
            resp = await self.api._client.get("https://temp.ftstoresz.com/js/username.txt")
            self.names = [w for w in resp.text.split() if w.isalpha()][:5000]
        except Exception as exc:
            log.warning("gagal ambil kamus nama: %s", exc)
        if not self.names:
            self.names = ["user", "mail", "inbox", "temp", "anon", "hello", "test"]
        log.info("siap: %d domain, %d nama", len(self.domains), len(self.names))

    async def post_shutdown(self, app: Application) -> None:
        for items in list(self.book.values()):
            for item in items:
                if item.task and not item.task.done():
                    item.task.cancel()
        await self.api.close()

    # ---------- helpers ----------
    def mine(self, chat_id: int) -> list[Address]:
        return self.book.setdefault(chat_id, [])

    def find(self, chat_id: int, email: str) -> Address | None:
        return next((a for a in self.mine(chat_id) if a.email == email), None)

    def stop_watch(self, item: Address) -> None:
        item.cancelled = True
        if item.task and not item.task.done():
            item.task.cancel()

    def drop(self, item: Address) -> None:
        items = self.mine(item.chat_id)
        if item in items:
            items.remove(item)
        self.stop_watch(item)

    async def render_panel(self, item: Address, note: str = "") -> None:
        if not item.panel_id:
            return
        lines = [
            "<b>Alamat aktif</b>",
            f"<code>{html.escape(item.email)}</code>",
            "",
            note or "Menunggu mail…",
        ]
        if item.found:
            lines.append("")
            lines.append("<b>Kode diterima:</b>")
            lines.extend(f"<code>{html.escape(c)}</code>" for c in item.found[-5:])
        if item.mails:
            lines.append("")
            lines.append(f"<i>{len(item.mails)} mail masuk · {int(time.time() - item.created)}s</i>")
        keyboard = InlineKeyboardMarkup(
            [
                [
                    InlineKeyboardButton("Salin alamat", callback_data=f"copy:{item.email}"),
                    InlineKeyboardButton("Hapus", callback_data=f"del:{item.email}"),
                ]
            ]
        )
        try:
            await self.app.bot.edit_message_text(
                "\n".join(lines),
                chat_id=item.chat_id,
                message_id=item.panel_id,
                parse_mode=ParseMode.HTML,
                reply_markup=keyboard,
            )
        except Exception as exc:
            log.debug("edit panel gagal: %s", exc)

    # ---------- commands ----------
    async def cmd_start(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        text = (
            "<b>Temp-mail OTP reader</b>\n\n"
            "/new — bikin alamat acak, langsung dipantau\n"
            "/list — lihat alamat aktif\n"
            "/hapus — hapus alamat beserta semua mail-nya\n\n"
            "Bot cek inbox tiap 5 detik dan <b>hanya</b> mengirim kode verifikasi. "
            "Mail lain cuma dihitung. Alamat mati sendiri setelah 15 menit."
        )
        await update.message.reply_text(text, parse_mode=ParseMode.HTML)

    async def cmd_new(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = update.effective_chat.id
        items = self.mine(chat_id)
        if len(items) >= MAX_ADDRESSES:
            await update.message.reply_text(
                f"Maksimal {MAX_ADDRESSES} alamat. Hapus satu dulu lewat /hapus."
            )
            return
        if not self.domains:
            try:
                self.domains = await self.api.domains()
            except Exception:
                pass
        if not self.domains:
            await update.message.reply_text("Domain temp-mail sedang tidak tersedia, coba lagi.")
            return

        address = f"{random.choice(self.names)}{random.randint(100, 999)}@{random.choice(self.domains)}"
        item = Address(chat_id, address)
        items.append(item)
        panel = await update.message.reply_text(
            f"<b>Alamat aktif</b>\n<code>{html.escape(address)}</code>",
            parse_mode=ParseMode.HTML,
        )
        item.panel_id = panel.message_id
        item.task = asyncio.create_task(self.watch(item))
        await self.render_panel(item, "Memantau inbox…")

    async def cmd_list(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        items = self.mine(update.effective_chat.id)
        if not items:
            await update.message.reply_text("Belum ada alamat. Pakai /new.")
            return
        rows = [
            [InlineKeyboardButton(f"{a.email} · {len(a.found)} kode", callback_data=f"copy:{a.email}")]
            for a in items
        ]
        await update.message.reply_text(
            "<b>Alamat aktif</b>\nTekan untuk salin.",
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup(rows),
        )

    async def cmd_delete(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        items = self.mine(update.effective_chat.id)
        if not items:
            await update.message.reply_text("Belum ada alamat untuk dihapus.")
            return
        rows = [[InlineKeyboardButton(a.email, callback_data=f"del:{a.email}")] for a in items]
        await update.message.reply_text(
            "Pilih alamat yang dihapus:", reply_markup=InlineKeyboardMarkup(rows)
        )

    async def cmd_stop(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        items = list(self.mine(update.effective_chat.id))
        if not items:
            await update.message.reply_text("Tidak ada pantauan aktif.")
            return
        for item in items:
            self.stop_watch(item)
            await self.render_panel(item, "<b>Pantauan dihentikan.</b> Alamat tetap ada.")
        await update.message.reply_text(f"{len(items)} pantauan dihentikan.")

    async def on_button(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        query = update.callback_query
        action, email = query.data.split(":", 1)
        chat_id = query.message.chat_id
        item = self.find(chat_id, email)
        if not item:
            await query.answer("Alamat sudah tidak aktif.", show_alert=True)
            return

        if action == "copy":
            await query.answer(email, show_alert=True)
            return

        if action == "del":
            await query.answer("Menghapus…")
            self.drop(item)
            removed = 0
            try:
                for mail in await self.api.list_emails(email, limit=MAX_MAIL_PER_ADDRESS):
                    if await self.api.delete_email(mail["id"]):
                        removed += 1
            except Exception as exc:
                log.warning("hapus mail gagal: %s", exc)
            if item.panel_id:
                try:
                    await self.app.bot.edit_message_text(
                        f"<b>Dihapus</b>\n<code>{html.escape(email)}</code>\n{removed} mail dibersihkan.",
                        chat_id=chat_id,
                        message_id=item.panel_id,
                        parse_mode=ParseMode.HTML,
                    )
                except Exception:
                    pass

    async def on_text(self, update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
        chat_id = update.effective_chat.id
        address = (update.message.text or "").strip().strip("<>").lower()
        if not is_email(address):
            await update.message.reply_text(
                "Kirim alamat <code>nama@domain</code>, atau /new untuk bikin baru.",
                parse_mode=ParseMode.HTML,
            )
            return
        if self.find(chat_id, address):
            await update.message.reply_text("Alamat itu sudah ada di daftar.")
            return
        if len(self.mine(chat_id)) >= MAX_ADDRESSES:
            await update.message.reply_text(f"Maksimal {MAX_ADDRESSES} alamat.")
            return
        item = Address(chat_id, address)
        self.mine(chat_id).append(item)
        panel = await update.message.reply_text(
            f"<b>Alamat aktif</b>\n<code>{html.escape(address)}</code>", parse_mode=ParseMode.HTML
        )
        item.panel_id = panel.message_id
        item.task = asyncio.create_task(self.watch(item))
        await self.render_panel(item, "Memantau inbox…")

    # ---------- core ----------
    async def watch(self, item: Address) -> None:
        try:
            try:
                for mail in await self.api.list_emails(item.email, limit=30):
                    if age_seconds(mail.get("received_at")) > SKIP_OLDER_THAN:
                        item.seen.add(mail["id"])
            except Exception as exc:
                log.warning("baseline %s: %s", item.email, exc)

            quiet = 0
            while not item.cancelled:
                if time.time() - item.created > WATCH_TIMEOUT:
                    self.stop_watch(item)
                    await self.render_panel(item, "<b>Waktu habis.</b> Alamat tetap bisa dipakai, /new lagi.")
                    return
                await asyncio.sleep(POLL_INTERVAL)
                if item.cancelled:
                    return

                try:
                    mails = await self.api.list_emails(item.email, limit=20)
                except Exception as exc:
                    log.warning("poll %s: %s", item.email, exc)
                    continue

                fresh = [m for m in mails if m["id"] not in item.seen]
                if not fresh:
                    quiet += 1
                    if quiet % 12 == 0:
                        await self.render_panel(item, "Menunggu mail…")
                    continue
                quiet = 0

                codes = 0
                for mail in reversed(fresh):
                    item.seen.add(mail["id"])
                    item.mails.append(mail)
                    try:
                        full = await self.api.get_email(mail["id"])
                    except Exception:
                        full = mail
                    # Simpan mail terakhir untuk debugging ekstraksi
                    # (body mentah: HTML + teks asli dari server).
                    try:
                        dump_dir = BASE_DIR / "_samples"
                        dump_dir.mkdir(exist_ok=True)
                        (dump_dir / "last.json").write_text(
                            json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8"
                        )
                    except Exception:
                        pass
                    code = extract_code(
                        full.get("subject", ""),
                        full.get("text_content") or "",
                        full.get("html_content") or "",
                    )
                    if code:
                        codes += 1
                        item.found.append(code)
                        await self.app.bot.send_message(
                            item.chat_id,
                            f"<b>Kode:</b> <code>{html.escape(code)}</code>\n"
                            f"<i>{html.escape(full.get('subject') or 'tanpa subjek')}</i>\n"
                            f"dari {html.escape(full.get('from_address') or '?')}",
                            parse_mode=ParseMode.HTML,
                        )
                    else:
                        # Kode tidak dikenali: kirim potongan body supaya bisa dibaca manual.
                        snippet = strip_html(full.get("html_content") or "") or (
                            full.get("text_content") or ""
                        )
                        snippet = re.sub(r"\s+", " ", snippet).strip()[:400]
                        await self.app.bot.send_message(
                            item.chat_id,
                            "<b>Mail masuk, kode tidak dikenali.</b>\n"
                            f"<i>{html.escape(full.get('subject') or 'tanpa subjek')}</i>\n"
                            f"dari {html.escape(full.get('from_address') or '?')}\n\n"
                            f"<blockquote>{html.escape(snippet) or '(body kosong)'}</blockquote>",
                            parse_mode=ParseMode.HTML,
                        )

                if codes:
                    await self.render_panel(item, f"<b>{codes} kode terkirim.</b> Masih memantau…")
                else:
                    await self.render_panel(item, "Mail masuk, tanpa kode. Menunggu…")
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            log.exception("watch mati: %s", exc)
            await self.render_panel(item, "<b>Error.</b> Pantauan berhenti.")

    async def on_error(self, update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
        err = context.error
        if isinstance(err, (NetworkError, TimedOut)):
            log.warning("jaringan: %s", err)
            return
        log.error("update gagal: %s", err, exc_info=err)

    def run(self) -> None:
        self.app.add_error_handler(self.on_error)
        self.app.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("TELEGRAM_BOT_TOKEN belum diisi (env atau .env).")
    Bot(token).run()


if __name__ == "__main__":
    main()
