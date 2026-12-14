# paypal-flow

Login PayPal → lewati OTP lewat temp mail → tautkan kartu → lapor Telegram.
Dua mode: **manual** (satu akun, isi di prompt) dan **wordlist** (batch, resume).

## Pasang

```bash
cd /root/chipai-brain/projects/paypal-addcard
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/patchright install chromium
cp .env.example .env      # isi TELEGRAM_BOT_TOKEN & TELEGRAM_CHAT_ID kalau mau notif
```

## Jalan

```bash
.venv/bin/python main.py tg-login     # sekali saja: login Telegram Web (bot pembaca kode)
.venv/bin/python main.py              # pilih 1 (manual) atau 2 (wordlist)
.venv/bin/python main.py --headless   # tanpa jendela
.venv/bin/python main.py --resume     # lanjut batch dari index terakhir
```

Kode OTP diambil dari bot `@temptcode_bot` di Telegram Web. Sesi login Telegram
disimpan di profil `.profile/`, jadi `tg-login` cukup sekali (ulangi kalau sesi
kedaluwarsa — gejalanya `VERIFY_BLOCKED: Telegram Web belum login`).

Wordlist: `inputs/accounts.txt` (`email:password`) dan `inputs/cards.txt`
(`nomor|exp|cvv|nama`). Kartu diputar berurutan per akun (`index % jumlah kartu`).
Alamat penagihan Indonesia acak diambil dari `data/addresses_id.jsonl`
(1200 baris, 36 provinsi, 105 kota) — di-generate ulang dengan
`scripts/gen_addresses.py`.

## Hasil

Tiga status: `SUCCESS`, `VERIFY_BLOCKED` (kartu minta konfirmasi tambahan,
screenshot disimpan), `FAILED` (alasan di log). Ringkasan dikirim ke Telegram
dalam tiga blok terpisah. Log: `logs/app.log`, screenshot: `screenshots/<run_id>/`
(maks `SHOT_LIMIT` per run).

## Struktur

- `main.py` — CLI, pilih mode
- `runner.py` — validasi (Luhn, exp, email), wordlist, resume, orkestrasi
- `flows/` — `login`, `verify` (temp mail + regex OTP), `card`, `address`
- `core/` — `browser` (persistent context anti-bot), `humanize`, `retry`, `telegram`, `logger`
- `tests/` — 12 test: selector terhadap fixture HTML, validasi, format pesan

## Catatan

- Jalankan **headed** kalau DataDome sering menantang; headless hanya untuk batch malam.
- Selector temp mail ada di `data/temp_mail.json` — perbarui kalau markup situs berubah.
- `--resume` membaca `logs/progress.json`; hapus file itu untuk mulai dari awal.
- Jangan jalankan dua instance sekaligus (profil browser `.profile/` dipakai bersama).
