# PayPal Bot

Bot Telegram untuk tambah kartu PayPal. Semua jalan di server (Chromium headless), tidak perlu PC nyala.
Alur: email → password → kartu → OTP (dibaca otomatis dari bot Telegram) → tambah kartu di PayPal → lapor status.

```
engine/       engine browser (patchright) — login, verify, card, baca OTP
worker.py     antrian job + OTP temp-mail + sesi Telegram
db.py         SQLite: jobs, events, keys, settings
bot.py        bot Telegram (fitur identik)
```

## Pasang

```bash
bash setup.sh        # venv, dependensi, chromium, .env
./runner.sh          # atau: systemctl start paypal-botweb-bot
```

Isi `.env`: `BOT_TOKEN` (dari @BotFather). `BOT_ADMIN_IDS` kosong = bot bisa dipakai siapa saja;
isi dengan ID Telegram untuk membatasinya.

## Perintah bot

`/start` menu · `/tambah` tambah kartu · `/mail` alamat temp-mail · `/kode` pantau OTP ·
`/qr` kirim QR Telegram · `/jobs` riwayat · `/batal` hentikan.

## Telegram (OTP)

Kode OTP dibaca dari chat bot `@temptcode_bot` lewat Telegram Web, jadi sesi harus login dulu:

1. Dashboard → **Buat QR** (atau bot → `/qr`), lalu scan: Telegram → Settings → Devices → Add Device.
2. Sesi disimpan di `data/tg_profile` dan dipakai bot maupun web.
3. Job yang dikirim sebelum login akan berstatus `NEED_TELEGRAM`, bukan gagal.

## Bot Telegram

`/start` menu, `/tambah` alur tambah kartu, `/mail` alamat temp-mail, `/kode` pantau OTP,
`/qr` kirim QR Telegram, `/jobs` riwayat. Batasi pemakai dengan `BOT_ADMIN_IDS=123,456`.

## Status job

`QUEUED` → `RUNNING` → `SUCCESS` / `FAILED` / `VERIFY_BLOCKED` / `NEED_TELEGRAM`.
Password, nomor kartu, dan CVV dihapus dari DB begitu job selesai (disimpan hanya `card_last4`).

## Deploy

```bash
systemctl enable --now paypal-botweb-bot     # bot.py
```

Tidak ada web/API lagi — kontrol penuh lewat bot Telegram.

## OTP

Kalau email akun memakai domain temp-mail (`api-mail.ftstoresz.com`), kode dibaca langsung
lewat API inbox — tanpa Telegram Web, tanpa QR. Untuk email lain (Gmail dll) OTP tetap
butuh sesi Telegram Web (`data/tg_profile`), set `PAYPAL_OTP_VIA=telegram`.
