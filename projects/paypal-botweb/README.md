# PayPal Add Card — CLI laptop

Tool untuk tambah kartu di akun PayPal, dijalankan **di laptop kamu** dengan browser terlihat.
Kode OTP diisi tangan sendiri — tool tidak membaca bot, tidak butuh API key, tidak butuh server.

## Alur

1. Tool tanya: **manual** atau **wordlist**
2. Email dikirim ke bot `@temptcode_bot` di Telegram Web, ditunggu sampai bot membalas
   *"menunggu informasi alamat email"* — artinya bot siap menangkap kode
3. Browser dibuka ke `paypal.com`, email + password diisi otomatis
4. Di halaman verifikasi, tool memilih **"Get an email"**
5. Browser **dibiarkan terbuka**. Kamu ambil kode dari Telegram, paste sendiri di halaman PayPal
6. Begitu beranda akun terbuka, tool lanjut: menu **Kartu → Tambah kartu** → isi nomor,
   exp, CVV, alamat → simpan
7. Status tiap akun dicetak di terminal; di akhir ada rekap akun mana yang berhasil
   (juga disimpan di `logs/rekap-*.txt`)

## Pasang (sekali)

Butuh **Python 3.10+** dan **Google Chrome** terpasang di laptop.

```bash
bash setup.sh          # Linux/macOS
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt   # Windows
```

Kalau Chrome tidak ada, tool otomatis memakai Chromium bawaan patchright
(`python -m patchright install chromium`).

## Menjalankan

```bash
python cli.py                       # Linux/macOS
jalan.bat                           # Windows: dobel-klik
```

Pilihan cepat:

```bash
python cli.py --mode manual                  # langsung isi satu akun
python cli.py --mode wordlist                # pakai wordlist.txt
python cli.py --mode wordlist --file lain.txt
python cli.py --code-timeout 1800            # batas tunggu paste kode (detik)
python cli.py --keep-telegram                # jendela Telegram tidak ditutup
```

## Format wordlist

Satu file (`wordlist.txt`), dua blok dipisah pagar `---`.
Blok atas: email (satu per baris). Blok bawah: data kartu, urutannya sama dengan email.

```
email1@gmail.com
email2@gmail.com

---

password1|4111111111111111|12/29|123|NAMA SATU
password2|5555444433332222|01/28|456|NAMA DUA
```

- Kolom kartu: `password | nomor | exp | cvv` — nama pemilik opsional
- `password` boleh dikosongkan (`|4111111111111111|12/29|123`) kalau tidak dipakai
- Format satu baris juga masih diterima: `email|password|cc|exp|cvv`
- Baris diawali `#` = komentar, diabaikan

Kalau jumlah email dan data kartu tidak sama, tool memberi tahu dan hanya memakai pasangan
yang lengkap.

## Login Telegram (sekali saja)

Saat pertama jalan, jendela Telegram Web terbuka dan kemungkinan minta login:
scan QR pakai HP (Telegram → Settings → Devices → Link Desktop), lalu tekan Enter di terminal.
Sesi disimpan di `data/tg_profile`, jadi berikutnya tidak perlu scan lagi.

## Struktur

```
cli.py                  program utama (menu, status, rekap)
engine/                 mesin browser: login, verify, kartu, alamat, baca bot
  flows/login.py        isi email + password
  flows/verify.py       pilih "Get an email"
  flows/card.py         menu kartu → form → submit
  flows/code_bot.py     kirim email ke @temptcode_bot
  flows/address.py      isi alamat billing (data di data/addresses_id.jsonl)
wordlist.txt            daftar akun
logs/                   rekap + log
screenshots/            bukti kalau ada langkah gagal
```

## Catatan

- Satu akun diproses sampai selesai sebelum akun berikutnya (jeda 8–18 detik), karena
  kode OTP harus di-paste manual satu per satu.
- Kalau PayPal menampilkan captcha/diblokir, akun ditandai `GAGAL` dan screenshot disimpan.
- Kartu & password tidak ditulis ke log; yang dicatat hanya 4 digit terakhir.
- Isi folder lama (`bot.py`, `worker.py`, `db.py`, `runner.sh`) adalah versi server yang
  dipakai bot Telegram; tidak dipakai oleh `cli.py`.
