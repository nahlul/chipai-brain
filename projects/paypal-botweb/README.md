# PayPal Add Card — CLI laptop

Tool untuk tambah kartu di akun PayPal, dijalankan **di laptop kamu** dengan browser terlihat.
Telegram sepenuhnya urusan kamu: tool tidak membuka Telegram, tidak login, tidak membaca bot.
Tool hanya menyiapkan halaman PayPal sampai meminta kode, lalu menunggu kamu paste sendiri.

## Alur

1. Tool tanya: **manual** atau **wordlist**
2. Browser dibuka ke `paypal.com`, email + password diisi otomatis
3. Di halaman verifikasi, tool memilih **"Get an email"**
4. Browser **dibiarkan terbuka**. Kamu ambil kode dari Telegram sendiri, lalu paste
   di halaman PayPal — tool menunggu, tidak menyentuh apa pun
5. Begitu beranda akun terbuka, tool lanjut: menu **Kartu → Tambah kartu** → isi nomor,
   exp, CVV, alamat → simpan
6. Status tiap akun dicetak di terminal; di akhir ada rekap akun mana yang berhasil
   (juga disimpan di `logs/rekap-*.txt`)

Kalau PayPal menolak login (akun salah, diblokir, captcha), tool langsung berhenti untuk akun
itu dengan alasan yang jelas — tidak menunggu kode sampai timeout.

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

## Catatan OTP

Kode tidak dibaca otomatis. Kamu kirim email ke bot Telegram seperti biasa, ambil kodenya,
lalu paste di kolom yang muncul di halaman PayPal. Tool cuma menunggu sampai halaman berpindah
ke beranda akun.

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
