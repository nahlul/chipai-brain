# PayPal Add Card

Script lokal: buka browser di komputer sendiri, login PayPal, ambil kode dari email, buka menu Kartu, isi data, lapor status.

## Persiapan (sekali)

1. Install Python 3.10+ dari https://www.python.org/downloads/windows/ — **centang "Add python.exe to PATH"**.
2. Klik dua kali `install_windows.bat`.
3. Buka `.env` (Notepad) dan isi data akun, kartu, serta sumber kode email.

## Menjalankan

Klik dua kali `jalankan.bat`.

Kalau muncul verifikasi keamanan (slider), geser di jendela browser sampai lolos, lalu tekan Enter di terminal.

## Pilihan

- `jalankan.bat --dry-run` — isi form tanpa submit, untuk cek dulu.
- `jalankan.bat --keep 120` — biarkan browser terbuka 2 menit setelah selesai.
- `jalankan.bat --otp-only` — hanya buka halaman kode (http://127.0.0.1:8099/).
- `jalankan.bat --selftest` — tes komponen tanpa menyentuh PayPal.

## Sumber kode

- **temp mail ftstoresz** (default) — isi `TEMPMAIL_ADDRESS` saja, tanpa password. Saat PayPal minta kode, script membuka tab temp mail, menarik kode dari API, mengisinya, lalu submit.
- **mail.tm** — isi `MAIL_PROVIDER=mailtm`, `MAILTM_ADDRESS`, `MAILTM_PASSWORD`.
- **IMAP** (Gmail app password) — isi `MAIL_PROVIDER=imap`, `IMAP_USER`, `IMAP_PASSWORD`.
- **Manual** — kosongkan semua; kode diisi di http://127.0.0.1:8099/ atau di terminal.

## Catatan

- Profil browser disimpan di `.profile/` supaya sesi dan cookie keamanan dipakai ulang.
- Screenshot tiap langkah ada di `shots/`.
- Status akhir: BERHASIL / PENDING / GAGAL / TIDAK DIKETAHUI. PENDING berarti PayPal minta konfirmasi tambahan (kode bank, verifikasi kartu) — buka jendela browser kalau `--keep` dipakai.
- Jangan jalankan dua instance sekaligus; port 8099 dipakai.
