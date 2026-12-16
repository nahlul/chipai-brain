"""Bot Telegram: fitur sama dengan website (temp-mail, konek Telegram, tambah kartu).

Jalankan: python bot.py      (token dari .env: BOT_TOKEN / TELEGRAM_BOT_TOKEN)
"""

from __future__ import annotations

import asyncio
import html
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

import db
import worker

PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")

TOKEN = os.getenv("BOT_TOKEN", "").strip() or os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMINS = {
    int(x) for x in os.getenv("BOT_ADMIN_IDS", "").replace(";", ",").split(",")
    if x.strip().lstrip("-").isdigit()
}

EMAIL, PASSWORD, CC, EXP, CVV, CONFIRM = range(6)

STATUS_ICON = {
    "SUCCESS": "✅", "VERIFY_BLOCKED": "⚠️", "FAILED": "❌",
    "NEED_TELEGRAM": "🔑", "QUEUED": "⏳", "RUNNING": "🔄", "CANCELLED": "🚫",
}


def allowed(update: Update) -> bool:
    if not ADMINS:
        return True
    return bool(update.effective_chat and update.effective_chat.id in ADMINS)


def menu() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💳 Tambah Kartu", callback_data="add")],
        [InlineKeyboardButton("📧 Alamat Temp-Mail", callback_data="mail")],
        [InlineKeyboardButton("🔑 Konek Telegram", callback_data="tg")],
        [InlineKeyboardButton("📋 Riwayat", callback_data="jobs")],
    ])


async def guard(update: Update) -> bool:
    if allowed(update):
        return True
    await update.effective_message.reply_text("Bot ini privat.")
    return False


# ------------------------------------------------------------------ dasar


async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not await guard(update):
        return
    await update.message.reply_text(
        "<b>PayPal Add Card</b>\n"
        "1. Konek Telegram dulu (scan QR) supaya kode OTP bisa dibaca otomatis.\n"
        "2. Lalu tambah kartu: email → password → cc → exp → cvv.\n"
        "Status dikirim per langkah.",
        parse_mode=ParseMode.HTML,
        reply_markup=menu(),
    )


async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    await cmd_start(update, ctx)


async def on_button(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    data = query.data or ""
    if not allowed(update):
        await query.edit_message_text("Bot ini privat.")
        return

    if data == "add":
        # ditangani ConversationHandler (entry point callback "add")
        return

    if data == "mail":
        address = await asyncio.to_thread(worker.make_address)
        await query.edit_message_text(
            f"<b>Alamat temp-mail</b>\n<code>{html.escape(address)}</code>\n\n"
            "Kode OTP akan dibaca otomatis saat proses tambah kartu.",
            parse_mode=ParseMode.HTML,
            reply_markup=menu(),
        )
        return

    if data == "tg":
        status = await asyncio.to_thread(worker.tg_status)
        state = status.get("state")
        if state == "connected":
            await query.edit_message_text("✅ Telegram sudah tersambung.", reply_markup=menu())
            return
        await asyncio.to_thread(worker.tg_connect, 10)
        await query.edit_message_text("Membuat QR… tunggu ±20 detik lalu kirim /qr")
        return

    if data == "jobs":
        await cmd_jobs(update, ctx)
        return


# ------------------------------------------------------------------ temp mail


async def cmd_mail(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not await guard(update):
        return
    address = await asyncio.to_thread(worker.make_address)
    ctx.chat_data["mail"] = address
    await update.message.reply_text(
        f"<b>Alamat temp-mail</b>\n<code>{html.escape(address)}</code>\n\n"
        "Pakai /kode untuk memantau kode OTP dari inbox ini.",
        parse_mode=ParseMode.HTML,
    )


async def cmd_kode(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not await guard(update):
        return
    address = ctx.chat_data.get("mail")
    if not address:
        await update.message.reply_text("Belum ada alamat. Pakai /mail dulu.")
        return
    await update.message.reply_text(f"Memantau inbox {address} (maks 2 menit)…")
    code = await asyncio.to_thread(worker.latest_code, address, 120)
    await update.message.reply_text(
        f"Kode: <code>{code}</code>" if code else "Tidak ada kode masuk sampai batas waktu.",
        parse_mode=ParseMode.HTML,
    )


# ------------------------------------------------------------------ telegram QR


async def cmd_qr(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not await guard(update):
        return
    status = await asyncio.to_thread(worker.tg_status)
    if status.get("state") == "connected":
        await update.message.reply_text("✅ Telegram sudah tersambung.")
        return
    path = Path(status["qr_path"])
    if not path.exists():
        await asyncio.to_thread(worker.tg_connect, 10)
        await update.message.reply_text("Membuat QR… coba /qr lagi dalam 20 detik.")
        return
    with path.open("rb") as fh:
        await update.message.reply_photo(
            fh,
            caption="Scan: Telegram → Settings → Devices → Add Device.\nQR berlaku ±30 detik.",
        )


# ------------------------------------------------------------------ riwayat


async def cmd_jobs(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not await guard(update):
        return
    rows = await asyncio.to_thread(db.list_jobs, None, 10)
    if not rows:
        await update.effective_message.reply_text("Belum ada job.", reply_markup=menu())
        return
    lines = ["<b>10 job terakhir</b>"]
    for r in rows:
        icon = STATUS_ICON.get(r["status"], "•")
        lines.append(
            f"{icon} <code>{html.escape(r['email'])}</code> ****{html.escape(r['card_last4'] or '----')}"
            f" — {html.escape(r['status'])} ({html.escape((r['reason'] or '-')[:60])})"
        )
    await update.effective_message.reply_text(
        "\n".join(lines), parse_mode=ParseMode.HTML, reply_markup=menu()
    )


# ------------------------------------------------------------------ tambah kartu


async def add_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    if update.callback_query:
        await update.callback_query.answer()
        reply = update.callback_query.edit_message_text
    else:
        reply = update.message.reply_text
    if not allowed(update):
        await reply("Bot ini privat.")
        return ConversationHandler.END
    ctx.chat_data["job"] = {}
    await reply(
        "Kirim <b>email PayPal</b>.\nKetik /batal untuk berhenti.", parse_mode=ParseMode.HTML
    )
    return EMAIL


async def add_email(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    ctx.chat_data["job"]["email"] = (update.message.text or "").strip()
    await update.message.reply_text("Kirim <b>password</b> akun:", parse_mode=ParseMode.HTML)
    return PASSWORD


async def add_password(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    ctx.chat_data["job"]["password"] = (update.message.text or "").strip()
    try:
        await update.message.delete()
    except Exception:  # noqa: BLE001
        pass
    await update.message.reply_text("Kirim <b>nomor kartu</b> (16 digit):", parse_mode=ParseMode.HTML)
    return CC


async def add_cc(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    ctx.chat_data["job"]["cc"] = (update.message.text or "").strip()
    await update.message.reply_text("Kirim <b>masa berlaku</b> (MM/YY):", parse_mode=ParseMode.HTML)
    return EXP


async def add_exp(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    ctx.chat_data["job"]["exp"] = (update.message.text or "").strip()
    await update.message.reply_text("Kirim <b>CVV</b>:", parse_mode=ParseMode.HTML)
    return CVV


async def add_cvv(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    ctx.chat_data["job"]["cvv"] = (update.message.text or "").strip()
    job = ctx.chat_data["job"]
    cc = job.get("cc", "")
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("✅ Jalankan", callback_data="run"),
         InlineKeyboardButton("✖ Batal", callback_data="cancel_run")],
    ])
    await update.message.reply_text(
        "<b>Konfirmasi</b>\n"
        f"Email : <code>{html.escape(job.get('email', ''))}</code>\n"
        f"Kartu : <code>{cc[:4]} **** **** {cc[-4:]}</code>\n"
        f"Exp   : {html.escape(job.get('exp', ''))}\n\n"
        "Kode OTP dibaca otomatis dari @temptcode_bot (Telegram harus tersambung).",
        parse_mode=ParseMode.HTML,
        reply_markup=keyboard,
    )
    return CONFIRM


async def add_run(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    query = update.callback_query
    await query.answer()
    if query.data == "cancel_run":
        ctx.chat_data.pop("job", None)
        await query.edit_message_text("Dibatalkan.", reply_markup=menu())
        return ConversationHandler.END

    job = ctx.chat_data.get("job") or {}
    try:
        job_id = await asyncio.to_thread(
            worker.submit, "bot", str(update.effective_chat.id),
            job.get("email", ""), job.get("password", ""), job.get("cc", ""),
            job.get("exp", ""), job.get("cvv", ""), "",
        )
    except Exception as exc:  # noqa: BLE001
        await query.edit_message_text(f"Gagal membuat job: {exc}")
        return ConversationHandler.END

    msg = await query.edit_message_text("⏳ Job masuk antrean…")
    last = ("", "")
    for _ in range(240):  # maks 20 menit
        await asyncio.sleep(5)
        row = await asyncio.to_thread(db.get_job, job_id)
        if not row:
            break
        state = (row["status"], row["step"])
        if state != last:
            last = state
            icon = STATUS_ICON.get(row["status"], "•")
            try:
                await msg.edit_text(
                    f"{icon} <b>{html.escape(row['status'])}</b>\n"
                    f"Email : <code>{html.escape(row['email'])}</code>\n"
                    f"Kartu : ****{html.escape(row['card_last4'] or '----')}\n"
                    f"Step  : {html.escape(row['step'])}\n"
                    f"Catatan: {html.escape((row['reason'] or '-')[:200])}",
                    parse_mode=ParseMode.HTML,
                )
            except Exception:  # noqa: BLE001
                pass
        if row["status"] in ("SUCCESS", "FAILED", "VERIFY_BLOCKED", "NEED_TELEGRAM", "CANCELLED"):
            shot = row.get("screenshot") or ""
            if shot and Path(shot).exists():
                with Path(shot).open("rb") as fh:
                    await update.effective_chat.send_photo(fh, caption=row["status"])
            await update.effective_chat.send_message("Selesai. Menu:", reply_markup=menu())
            break
    ctx.chat_data.pop("job", None)
    return ConversationHandler.END


async def add_cancel(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> int:
    ctx.chat_data.pop("job", None)
    await update.message.reply_text("Dibatalkan.", reply_markup=menu())
    return ConversationHandler.END


async def on_error(update: object, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    print("error:", ctx.error)


def main() -> None:
    if not TOKEN:
        raise SystemExit("BOT_TOKEN / TELEGRAM_BOT_TOKEN belum diisi di .env")
    worker.start_worker()
    app = Application.builder().token(TOKEN).build()

    conv = ConversationHandler(
        entry_points=[
            CommandHandler("tambah", add_start),
            CallbackQueryHandler(add_start, pattern=r"^add$"),
        ],
        states={
            EMAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_email)],
            PASSWORD: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_password)],
            CC: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_cc)],
            EXP: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_exp)],
            CVV: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_cvv)],
            CONFIRM: [CallbackQueryHandler(add_run, pattern=r"^(run|cancel_run)$")],
        },
        fallbacks=[CommandHandler("batal", add_cancel), CommandHandler("start", add_cancel)],
    )

    app.add_handler(conv)
    app.add_handler(CommandHandler(["start"], cmd_start))
    app.add_handler(CommandHandler(["help"], cmd_help))
    app.add_handler(CommandHandler(["mail", "new"], cmd_mail))
    app.add_handler(CommandHandler(["kode", "code"], cmd_kode))
    app.add_handler(CommandHandler(["qr", "konek"], cmd_qr))
    app.add_handler(CommandHandler(["jobs", "riwayat"], cmd_jobs))
    app.add_handler(CallbackQueryHandler(on_button))
    app.add_error_handler(on_error)

    print("bot jalan…")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
