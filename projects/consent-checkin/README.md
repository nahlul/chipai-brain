# Portal Diagnostik Jaringan & Verifikasi Identitas (Consent-Based Check-in)

Aplikasi web dua-halaman (Halaman Publik & Dashboard Admin) untuk mengecek IP publik, koordinat GPS, dan mengambil foto kamera depan dengan **persetujuan eksplisit** (*explicit consent*) serta **pratinjau langsung** sebelum dikirim ke dashboard admin.

## Fitur Utama

1. **Halaman Publik (`/`):**
   - **Diagnostik Koneksi:** Menampilkan IP publik client (`X-Forwarded-For` / `CF-Connecting-IP` aware), sistem perangkat, dan waktu server.
   - **Persetujuan Transparan:** Menjelaskan data apa saja yang dikirim (foto selfie, koordinat GPS, IP, User-Agent, label pengguna, waktu) sebelum meminta izin browser.
   - **Kontrol Kamera & Lokasi:** Mengakses kamera depan (`facingMode: "user"`) dan `navigator.geolocation` hanya setelah pengguna mengisi ID (`user:1`, dll.) dan mencentang kotak persetujuan.
   - **Pratinjau & Pengulangan:** Pengguna melihat foto hasilnya terlebih dahulu dan bisa mengulang sebelum menekan **Kirim ke Admin**.

2. **Dashboard Admin (`/admin` — dapat juga dideploy di domain/web terpisah):**
   - **Autentikasi Token:** Dilindungi `X-Admin-Token` (file foto privat hanya dapat dimuat oleh admin terautentikasi).
   - **Pelacakan Urutan Kiriman per User:** Setiap pengiriman otomatis menghitung urutan kiriman untuk label pengguna tersebut (contoh: `user:1` · `kiriman ke-2` · `30/11/2026, 12.58.57`).
   - **Statistik & Riwayat:** Ringkasan total kiriman, user unik, IP unik, waktu terakhir masuk, thumbnail foto (klik untuk zoom penuh), dan link langsung ke OpenStreetMap.
   - **Auto-refresh & Export CSV:** Pembaruan otomatis setiap 5 detik dan ekspor log ke CSV.
   - **Deploy Terpisah (Cross-Origin):** CORS aktif dan field `API Base URL` di halaman login admin memungkinkan `admin.html` dibuka dari domain/port berbeda.

## Menjalankan Lokal / VPS

```bash
cd /root/chipai-brain/projects/consent-checkin
pip install -r requirements.txt

# Opsi A: Set token admin sendiri (disarankan di produksi)
export ADMIN_TOKEN="ganti-dengan-token-panjang-acak"
./run.sh 8085

# Opsi B: Token otomatis dibuat ke data/.admin_token
./run.sh 8085
```

- Halaman Publik: `http://localhost:8085/`
- Dashboard Admin: `http://localhost:8085/admin` (atau host `static/admin.html` di web terpisah dan isi `API Base URL` mengarah ke URL backend).

## Catatan Penting: HTTPS Wajib untuk Akses Kamera

Browser modern (Chrome, Safari, Firefox) **memblokir** `navigator.mediaDevices.getUserMedia` pada HTTP biasa selain `localhost` / `127.0.0.1`. Saat dideploy di VPS dengan domain atau IP publik, wajib pasang reverse proxy HTTPS (Nginx/Caddy + Let's Encrypt atau Cloudflare Tunnel).
