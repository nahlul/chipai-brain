"""Smoke test: render semua 8 tipe dokumen ke PDF, laporkan ukuran + jumlah halaman."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db, renderer
from db import DOC_META

SAMPLES = {
    "skak": {
        "nama": "Ankunding Dortha", "nim": "202201340018", "program_studi": "Sistem Informasi",
        "fakultas": "Sains & Teknologi", "semester": "Semester 6 (Enam)", "tahun_akademik": "2025/2026",
        "keperluan": "pengajuan beasiswa prestasi akademik", "kota": "Palembang",
    },
    "transkrip": {
        "nama": "Ankunding Dortha", "nim": "202201340018", "program_studi": "Sistem Informasi",
        "fakultas": "Sains & Teknologi", "angkatan": "2022", "catatan": "", "kota": "Palembang",
        "mata_kuliah": [
            {"kode": "SI101", "nama": "Algoritma & Pemrograman", "sks": 3, "nilai": "A", "bobot": 4},
            {"kode": "SI102", "nama": "Basis Data", "sks": 3, "nilai": "A", "bobot": 4},
            {"kode": "SI201", "nama": "Jaringan Komputer", "sks": 3, "nilai": "B", "bobot": 3},
            {"kode": "SI202", "nama": "Rekayasa Perangkat Lunak", "sks": 3, "nilai": "A", "bobot": 4},
            {"kode": "SI301", "nama": "Kecerdasan Buatan", "sks": 3, "nilai": "B", "bobot": 3},
        ],
    },
    "kuitansi_akademik": {
        "diterima_dari": "Ankunding Dortha (NIM 202201340018)", "jumlah": 8750000,
        "untuk": "Pembayaran Uang Kuliah Tunggal (UKT) Semester Ganjil 2025/2026",
        "metode": "Transfer Bank / Virtual Account", "no_referensi": "VA-8891-2026", "kota": "Palembang",
    },
    "sertifikat": {
        "nama": "Ankunding Dortha", "jenis": "Sertifikat Kelulusan",
        "peran": "Peserta", "kegiatan": "Pelatihan Cloud Infrastructure & DevOps Angkatan VII",
        "tanggal_mulai": "2026-11-10", "tanggal_selesai": "2026-11-14",
        "lokasi": "Gedung Inovasi Teknologi, Jakarta", "durasi": 40, "kota": "Jakarta",
    },
    "idcard": {
        "nama": "Ankunding Dortha", "peran": "Cloud Engineer", "id_number": "EMP-2026-0041",
        "unit": "Infrastruktur & Operasional", "berlaku_hingga": "2027-12-31",
    },
    "invoice": {
        "klien": "PT Nusantara Retail Indonesia", "alamat_klien": "Jl. Sudirman Kav. 52-53, Jakarta Selatan 12190",
        "jatuh_tempo": "2026-12-15", "diskon_persen": 5, "pajak_persen": 11, "kota": "Jakarta",
        "catatan": "Pembayaran ditransfer ke rekening perusahaan paling lambat pada tanggal jatuh tempo.",
        "items": [
            {"deskripsi": "Implementasi server VPS & konfigurasi reverse proxy", "qty": 1, "harga": 8500000},
            {"deskripsi": "Setup CI/CD pipeline (GitHub Actions)", "qty": 1, "harga": 4500000},
            {"deskripsi": "Migrasi database & optimasi query", "qty": 3, "harga": 1250000},
        ],
    },
    "kuitansi_bisnis": {
        "diterima_dari": "PT Nusantara Retail Indonesia", "jumlah": 18232500,
        "untuk": "Pelunasan Invoice INV/SDN/2026/0001 — Implementasi Infrastruktur Cloud",
        "metode": "Transfer Bank BCA", "no_referensi": "TRX-20261201-8891", "kota": "Jakarta",
    },
    "penawaran": {
        "kepada": "PT Nusantara Retail Indonesia", "alamat": "Jl. Sudirman Kav. 52-53, Jakarta Selatan",
        "perihal": "pengembangan platform e-commerce terintegrasi", "pajak_persen": 11,
        "berlaku_hingga": "2026-12-20", "kota": "Jakarta",
        "syarat": "Harga belum termasuk biaya perjalanan dinas.\nPembayaran 50% di muka, 50% setelah serah terima.\nWaktu pengerjaan 8 minggu kerja.",
        "items": [
            {"deskripsi": "Analisis kebutuhan & desain arsitektur sistem", "qty": 1, "harga": 6500000},
            {"deskripsi": "Pengembangan frontend Next.js (responsif)", "qty": 1, "harga": 18500000},
            {"deskripsi": "Pengembangan backend FastAPI + MongoDB", "qty": 1, "harga": 16500000},
        ],
    },
}


def main():
    ok, fail = 0, 0
    for doc_type, raw in SAMPLES.items():
        meta = DOC_META[doc_type]
        profile = db.get_profile(meta["category"])
        data = raw
        # gunakan normalisasi dari app
        import importlib
        try:
            app_mod = importlib.import_module("app")
            data = app_mod.normalize_payload(doc_type, raw)
        except Exception as e:
            print("  (skip normalisasi:", e, ")")
        serial = f"{profile.get('code','ORG')}/{meta['code']}/2026/9001"
        digest = "0" * 64
        html_str = renderer.render_html(doc_type, data, profile, serial, digest,
                                        "https://docgen.chiphoster.com", db.LOGOS_DIR)
        out = os.path.join(db.PDFS_DIR, f"_smoke_{doc_type}.pdf")
        try:
            size = renderer.render_pdf(html_str, out)
            print(f"  OK   {doc_type:20s} {size/1024:7.1f} KB  html={len(html_str)//1024}KB")
            ok += 1
        except Exception as exc:
            print(f"  FAIL {doc_type:20s} {type(exc).__name__}: {exc}")
            fail += 1
    print(f"\nHASIL: {ok} sukses, {fail} gagal")


if __name__ == "__main__":
    main()