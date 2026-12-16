# PayPal Bot-Web

Satu engine, dua antarmuka: **bot Telegram** dan **website (FastAPI + dashboard)**, fitur sama.
Alur: email → password → kartu → OTP (dibaca otomatis dari bot Telegram) → tambah kartu di PayPal → lapor status.

```
engine/       engine browser (patchright) — login, verify, card, baca OTP
worker.py     antrian job + sesi Telegram + temp-mail (dipakai bot & web)
db.py         SQLite: jobs, events, keys, settings
app.py        FastAPI + API key + dashboard
bot.py        bot Telegram (fitur identik)
static/       dashboard
```

## Pasang

```bash
bash setup.sh          # venv, dependensi, chromium, .env, API key admin
./runner.sh web 8099   # dashboard + API  → http://127.0.0.1:8099
./runner.sh bot        # bot telegram (butuh BOT_TOKEN di .env)
```

`setup.sh` mencetak API key admin sekali. Kalau terlewat: `cat data/.agent_key`.

## API key

Semua endpoint (kecuali `/health` dan `/`) butuh key:

```bash
curl -H "X-API-Key: pk_..." https://paypal.chiphoster.com/api/me
# atau ?key=pk_...
```

Key admin (`AGENT_API_KEY` di `.env`, atau `data/.agent_key` bila kosong) bisa membuat,
menonaktifkan, dan menghapus key lain. Key biasa hanya melihat job miliknya sendiri.

| Method | Path | Fungsi |
|---|---|---|
| GET | `/health` | status (tanpa key) |
| GET | `/api/me` | identitas key |
| POST | `/api/jobs` | kirim job tambah kartu |
| GET | `/api/jobs` | daftar job |
| GET | `/api/jobs/{id}` | detail + event |
| POST | `/api/tempmail/new` | alamat temp-mail baru |
| GET | `/api/tempmail/{addr}/messages` | isi inbox |
| GET | `/api/tempmail/{addr}/code?timeout=120` | tunggu kode OTP |
| GET | `/api/telegram/status` | status sesi Telegram |
| POST | `/api/telegram/connect` | mulai login (QR ditulis ke `data/tg_qr.png`) |
| GET | `/tg/qr.png` | gambar QR |
| GET/POST | `/api/keys`, `/api/keys/{name}/disable|enable`, DELETE | kelola key (admin) |

Contoh:

```bash
curl -X POST https://paypal.chiphoster.com/api/jobs \
  -H "X-API-Key: pk_..." -H "Content-Type: application/json" \
  -d '{"email":"akun@mail.com","password":"...","cc":"4111111111111111","exp":"12/29","cvv":"123"}'
```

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
systemctl enable --now paypal-botweb     # uvicorn 127.0.0.1:8099
```

Tunnel Cloudflare (`/etc/cloudflared/config.yml`): `paypal.chiphoster.com → 127.0.0.1:8099`.
