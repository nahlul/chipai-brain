# DocForge — Generator Dokumen Resmi & Verifikasi QR

Platform manajemen dan penerbitan dokumen terverifikasi dalam satu aplikasi:
- **Dokumen Akademik:** Surat Keterangan Aktif Kuliah, Transkrip Nilai (IPK otomatis), Kuitansi UKT/SPP.
- **Sertifikat & ID Card:** Sertifikat kegiatan (A4 landscape), Kartu Identitas CR80 (85.6 × 54 mm) + foto, serta **Bulk Generate CSV → ZIP**.
- **Dokumen Bisnis:** Invoice / Faktur Tagihan (diskon & PPN otomatis), Kuitansi Pembayaran, Surat Penawaran Harga.

Setiap dokumen mendapat **nomor serial unik**, **hash SHA-256**, dan **QR code** menuju `/verify/<serial>` untuk pengecekan keaslian publik, lengkap dengan fitur **cabut (revoke)** dan **terbitkan ulang (reissue)** di dashboard admin.

## Menjalankan

```bash
cd /root/chipai-brain/projects/docgen
./venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8090
```

- Beranda: `/`
- Studio Generator: `/app`
- Dashboard Admin & Pengaturan Institusi: `/admin`
- Verifikasi Publik: `/verify` (atau `/verify/<serial>`)
- Token Admin tersimpan di `data/.admin_token` (atau env `ADMIN_TOKEN`).
