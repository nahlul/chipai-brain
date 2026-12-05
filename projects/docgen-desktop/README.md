# DocForge Desktop

Aplikasi PC untuk generator dokumen resmi — versi desktop dari `../docgen`.
Jalan **offline**, tanpa server web, tanpa internet. Mesin render PDF sama
(WeasyPrint), jadi hasil dokumen identik dengan versi web.

## Cara jalan (tanpa build)

```bash
cd /root/chipai-brain/projects/docgen
../docgen-desktop/venv/bin/python ../docgen-desktop/desktop.py
```

Atau langsung dari folder ini:

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-desktop.txt
python desktop.py
```

Yang terjadi saat dijalankan:

1. Server kecil (FastAPI) menyala di `127.0.0.1` pada port acak — **hanya lokal**.
2. Jendela aplikasi terbuka (pywebview / WebView2 di Windows).
   Kalau WebView2 tidak tersedia → otomatis fallback ke browser default.
3. Token admin dibaca otomatis dari file lokal, jadi tidak perlu ketik.
4. PDF ditulis ke folder pengguna, plus tombol simpan ke `exports/`.

### Flag

| Flag | Fungsi |
|---|---|
| `--headless` | server saja, tanpa jendela (untuk uji/otomatis) |
| `--browser` | paksa buka di browser default |
| `--port 8765` | pakai port tetap |

## Lokasi data

| OS | Folder |
|---|---|
| Windows | `%USERPROFILE%\DocForge` |
| macOS / Linux | `~/DocForge` |

Isi: `data/docgen.db` (SQLite), `data/pdfs/`, `data/logos/`, `exports/`, `.admin_token`.
Bisa dipindah lewat env `DOCFORGE_HOME`.

## Build menjadi aplikasi

**Windows** (harus dijalankan di Windows, PyInstaller tidak cross-compile):

```bat
build_windows.bat
```
Hasil: `dist\DocForge\DocForge.exe` — bisa di-double-click, tanpa perlu Python.

**Linux:**

```bash
./build_linux.sh
```
Hasil: `dist/DocForge/DocForge`.

## Catatan

- **QR verifikasi** di dokumen menunjuk ke `http://127.0.0.1:<port>` saat mode desktop,
  jadi hanya valid di komputer itu. Kalau perlu diverifikasi orang lain, jalankan
  versi web (`https://docgen.chiphoster.com`) atau set `VERIFY_BASE` ke domain publik.
- Antivirus bisa memblokir `.exe` hasil build sendiri yang belum di-sign — normal.
- Aplikasi tidak menyimpan kredensial pihak ketiga dan tidak menjalankan perintah
  shell dari UI.