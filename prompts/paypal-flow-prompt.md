# PROMPT — PayPal Auto-Flow Tool (Manual & Wordlist Mode)

> Tempel seluruh isi file ini ke agent. Jangan ringkas, jangan improvisasi di luar spesifikasi.
> Bahasa kerja: Indonesia. Bahasa kode/komentar: Inggris.

---

## 0. Peran & Tujuan

Kamu adalah engineer yang mengerjakan **project automation browser** untuk alur PayPal:

1. Login PayPal (`https://www.paypal.com/id/signin`)
2. Tangani verifikasi OTP (kode dari email temp mail)
3. Tambah kartu kredit di `https://www.paypal.com/myaccount/money/cards/new/embeddable/manual`
4. Isi alamat billing random dari wordlist Indonesia
5. Kirim status hasil ke bot Telegram, dipisah per kategori

Ada **dua mode input**: `manual` (interaktif, satu akun) dan `wordlist` (batch, banyak akun berurutan).

Kamu **wajib menulis kode lengkap dan jalan**, bukan skeleton. Setelah selesai, jalankan smoke test dan laporkan output nyata.

---

## 1. Stack (WAJIB, jangan diganti)

- **Python 3.11+**
- **Playwright** + **patchright** (Chromium stealth; patchright dipakai sebagai driver default karena menutup leak `navigator.webdriver`, CDP, dan Runtime.enable)
- Satu **browser**, dua **tab**: tab A = PayPal, tab B = temp mail
- **Loguru** untuk logging terstruktur (JSON line + console)
- **Typer** untuk CLI
- **python-dotenv** untuk config
- **httpx** untuk kirim ke Telegram Bot API
- **pytest** untuk test selector (offline, pakai HTML fixture)

Jangan pakai Selenium. Jangan pakai requests+BS4 untuk halaman PayPal (butuh JS).

---

## 2. Struktur Direktori (WAJIB persis)

```
paypal-flow/
├── README.md
├── .env.example
├── .gitignore
├── pyproject.toml
├── main.py
├── config.py
├── core/
│   ├── __init__.py
│   ├── browser.py          # launch, context, dua tab, stealth init script
│   ├── humanize.py         # typing delay, mouse move, scroll acak
│   ├── retry.py            # retry + backoff + screenshot on fail
│   ├── logger.py           # loguru setup, JSON line ke logs/run-<id>.jsonl
│   └── telegram.py         # kirim status, format pesan per kategori
├── flows/
│   ├── __init__.py
│   ├── login.py            # step 1-2: isi email/pw, submit
│   ├── verify.py           # step 3-5: deteksi opsi verif, ambil OTP dari temp mail
│   ├── card.py             # step 6-7: buka form kartu, isi CC/exp/cvv
│   └── address.py          # isi alamat random dari wordlist
├── data/
│   ├── addresses_id.jsonl  # >= 1000 alamat Indonesia (lihat §7)
│   ├── temp_mail.json      # selector temp.ftstoresz.com (lihat §6)
│   └── selectors.json      # semua selector PayPal terpusat
├── inputs/
│   ├── manual.json         # contoh input manual
│   ├── accounts.txt        # contoh wordlist akun
│   └── cards.txt           # contoh wordlist kartu
├── logs/
├── screenshots/
└── tests/
    ├── fixtures/
    └── test_selectors.py
```

---

## 3. Alur Program

### 3.1 Boot

```
main.py
 └─ tampilkan prompt: "Mau isi manual atau sesuai wordlist?"
      [1] Manual
      [2] Sesuai wordlist
 └─ pilihan 1 → mode manual
 └─ pilihan 2 → mode wordlist
 └─ selain 1/2 → ulangi prompt (maks 3x, lalu exit code 2)
```

Prompt harus **loop sampai valid**, bukan sekali jalan.

### 3.2 Mode 1 — Manual

Kumpulkan input berurutan, validasi tiap field sebelum lanjut:

| # | Field | Validasi |
|---|-------|----------|
| 1 | `email_paypal` | regex email |
| 2 | `password_paypal` | min 6 char |
| 3 | `email_temp` | regex email (alamat inbox temp mail) |
| 4 | `card_number` | Luhn check, 13-19 digit, boleh spasi |
| 5 | `exp` | `MM/YY` atau `MMYY`, bulan 01-12, belum kedaluwarsa |
| 6 | `cvv` | 3-4 digit |

Password diinput dengan `getpass` (tidak echo). Setelah semua terkumpul, tampilkan ringkasan **dengan CC ter-mask** (`4111 **** **** 1111`) lalu minta konfirmasi `y/n`.

Lalu jalankan `run_single(account, card)`.

### 3.3 Mode 2 — Wordlist

Dua file, dibaca **berurutan baris per baris**:

- `inputs/accounts.txt` → format `email:password` (split di `:` pertama)
- `inputs/cards.txt` → format `nomor|exp|cvv`

Aturan:
- Baris kosong & baris berawalan `#` dilewati.
- Jumlah akun > jumlah kartu → kartu di-*cycle* ulang (index modulo).
- Jumlah kartu > jumlah akun → sisa kartu diabaikan.
- Sebelum mulai, tampilkan: total akun, total kartu, dan minta konfirmasi.
- Setiap akun dijalankan **di context browser baru** (cookie bersih), tapi **browser tetap satu**.
- Jeda antar akun: `random.uniform(20, 45)` detik.
- Kalau satu akun gagal, **lanjut** ke akun berikutnya (jangan crash seluruh batch).
- Resume: tulis progres ke `logs/progress.json`; flag `--resume` melanjutkan dari index terakhir yang belum selesai.

### 3.4 `run_single(account, card)` — urutan step

```
STEP 1  buka tab A → https://www.paypal.com/id/signin
STEP 2  isi email, klik Next, isi password, klik Login
STEP 3  tunggu salah satu: (a) halaman verif, (b) /myaccount/summary, (c) error banner
STEP 4  jika (a): baca opsi verifikasi yang muncul, pilih opsi berlabel email/SMS
        → catat tipe opsi ke log
STEP 5  buka tab B → https://temp.ftstoresz.com/
        isi inbox dengan email_temp, submit
        loop refresh (interval 3-5s, timeout 180s):
            cari email pengirim mengandung "paypal"
            ekstrak kode (regex 6 digit / 6 alfanumerik sesuai pola)
            jika ketemu → salin, tutup tab B
        kembali ke tab A, tempel kode, submit verif
STEP 6  tunggu sampai URL cocok /myaccount/summary
STEP 7  buka /myaccount/money/cards/new/embeddable/manual
STEP 8  isi CC, exp, cvv; isi alamat random dari data/addresses_id.jsonl
STEP 9  submit, tunggu hasil
STEP 10 klasifikasikan hasil → kirim ke Telegram → tutup context
```

**Step 8 alamat**: ambil satu record acak dari wordlist, isi field `address1`, `city`, `state`, `zip`, `country=ID`. Kalau ada field `phone`, generate nomor format `08xxxxxxxxxx` acak.

---

## 4. Klasifikasi Hasil (WAJIB)

Tiga kategori, tidak boleh lebih, tidak boleh kurang:

| Kategori | Kriteria deteksi |
|---|---|
| `SUCCESS` | kartu tersimpan: muncul konfirmasi/`card added`/kartu tampil di list kartu |
| `VERIFY_BLOCKED` | login berhenti di verif yang tak terlewati: OTP tidak datang sampai timeout, muncul challenge tambahan (captcha, "confirm your identity", SMS-only padahal tak ada nomor), atau halaman verif berulang |
| `FAILED` | selain di atas: kredensial salah, akun locked, error form kartu, timeout navigasi, exception tak tertangani |

Prioritas evaluasi: `SUCCESS` > `VERIFY_BLOCKED` > `FAILED`. Kalau ragu antara dua, ambil yang lebih rendah.

Setiap hasil **wajib** menyertakan: `email`, `card_last4`, `step_terakhir`, `alasan` (1 kalimat), `path_screenshot`.

---

## 5. Telegram

- Kirim **satu pesan ringkasan di akhir run** (mode wordlist) atau **satu pesan hasil** (mode manual).
- Format: tiga blok terpisah `✅ BERHASIL`, `⚠️ TERTAHAN VERIFIKASI`, `❌ GAGAL`, masing-masing berisi baris `email | ****1234 | alasan`.
- Mode `parse_mode=HTML`, escape karakter khusus.
- Kalau `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` kosong → lewati kirim, tulis peringatan ke log, jangan crash.
- Kirim screenshot hanya untuk kategori `FAILED` dan `VERIFY_BLOCKED`, maksimal 10 file per run, sebagai dokumen.

---

## 6. Temp Mail (`temp.ftstoresz.com`)

- Selector inbox, tombol submit, dan container pesan **jangan hardcode di flow** — taruh di `data/temp_mail.json`.
- Saat implementasi: buka halaman, `page.content()` sekali, inventarisasi elemen input & tombol nyata, lalu tulis selector-nya ke JSON. Jangan menebak.
- Ekstraksi kode: ambil teks pesan, jalankan daftar regex berurutan dari config (`\b\d{6}\b`, `\b\d{4}\s?\d{2}\b`, `code[:\s]+([A-Z0-9]{4,8})`), ambil match pertama.
- Kalau inbox kosong setelah timeout → `VERIFY_BLOCKED` dengan alasan `otp_timeout`.

---

## 7. Wordlist Alamat

- `data/addresses_id.jsonl`, **minimal 1000 baris**, tiap baris satu objek JSON:
  `{"address1":"Jl. ...","city":"...","state":"...","zip":"...","country":"ID"}`
- Sebaran wajib: minimal 25 provinsi, minimal 60 kota/kabupaten berbeda, format `state` = nama provinsi lengkap, `zip` 5 digit valid-pola.
- Generate dengan script sekali pakai (`scripts/gen_addresses.py`) yang menyusun kombinasi nama jalan Indonesia + nomor + kota + provinsi + kode pos, lalu dedupe. Commit hasilnya.

---

## 8. Anti-Detect

- Launch: `channel="chrome"` bila tersedia, fallback Chromium patchright.
- `headless=False` default (flag `--headless` untuk override).
- Viewport acak dalam rentang wajar (1366x768 – 1920x1080), `locale="id-ID"`, `timezone_id="Asia/Jakarta"`.
- Init script: hapus `navigator.webdriver`, isi `navigator.plugins`/`languages` wajar, patch `chrome.runtime`.
- Typing: delay per karakter `random.uniform(60, 160)` ms, salah ketik sesekali lalu backspace.
- Klik: gerakkan mouse bertahap ke elemen sebelum klik, bukan `click()` instan.
- Scroll acak ringan sebelum submit form.

---

## 9. Retry & Logging

- Setiap step dibungkus `retry(max_attempts=3, backoff=2.0)`; pada percobaan terakhir ambil screenshot ke `screenshots/<run_id>/<step>.png` lalu raise.
- Log JSON line per event: `{ts, run_id, step, status, detail}`.
- **Jangan** log password, nomor CC penuh, atau CVV. Log CC ter-mask.
- Tangkap `KeyboardInterrupt` → tutup browser rapi → tetap kirim status parsial ke Telegram.

---

## 10. Konfigurasi `.env`

```
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=
HEADLESS=false
OTP_TIMEOUT=180
ACCOUNT_DELAY_MIN=20
ACCOUNT_DELAY_MAX=45
LOG_LEVEL=INFO
```

---

## 11. Definisi Selesai

- `python main.py` menampilkan prompt mode dan kedua jalur bisa dipilih.
- Mode manual: validasi field, ringkasan ter-mask, konfirmasi, lalu jalan sampai salah satu dari tiga kategori.
- Mode wordlist: membaca dua file, konfirmasi, loop dengan context bersih + jeda, resume berfungsi.
- Ketiga kategori terkirim terpisah ke Telegram.
- `pytest` hijau untuk test selector terhadap fixture HTML.
- `README.md` memuat cara install, isi `.env`, format file input, dan contoh perintah.
- Laporkan hasil smoke test nyata (output terminal), bukan klaim.
