# Chipai Vault — arsip cadangan terenkripsi

File: `chipai-vault-2026-12-14.tar.gz.enc`
Algoritma: AES-256-CBC + PBKDF2 (200.000 iterasi).
SHA-256 plaintext: `0719dccccd9e7ab156fd0183cfb89cdfbe3b08059a5e0c132e839bc45f8f145a`

Password TIDAK disimpan di repo (repo ini publik). Password diserahkan langsung
ke Yang Mulia Nahlul via chat dan disimpan di `/root/.chipai-vault-pass` (mode 600)
pada mesin lama.

## Isi arsip

- `seulamat/db/mudik_db.dump` — PostgreSQL custom dump DB Seulamat Bush (58 TOC entries)
- `seulamat/backend.env`, `seulamat/uploads/`, `seulamat/storage/`, `seulamat/docs/`
- `seulamat/admin-credentials`, `seulamat/dbpass`
- `chipai/env/*` — .env Dishub (backend/frontend), paypal-addcard, tempmail-bot, admin token
- `chipai/db/*` — docgen.db, checkins.db, data halte Dishub, PDF/docgen assets
- `hermes/` — config.yaml, auth.json, cron, skills, memories (DAILY_NOTES.md), install.sh

## Cara restore

```bash
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -in chipai-vault-2026-12-14.tar.gz.enc \
  -out chipai-vault.tar.gz -pass pass:'<PASSWORD>'

# cek integritas
sha256sum chipai-vault.tar.gz   # harus 0719dccc...

tar xzf chipai-vault.tar.gz -C /root/restore

# database Seulamat
sudo -u postgres createdb mudik_db
sudo -u postgres pg_restore -d mudik_db /root/restore/seulamat/db/mudik_db.dump

# env
cp /root/restore/seulamat/backend.env /root/project-seulamat-bush/backend/.env
```

Kode sumber (clone ulang):
- `git clone git@github.com:nahlul/chipai-brain.git`
- `git clone git@github.com:nahlul/project-seulamat-bush.git`

## Post-restore

1. `npm install` di backend & frontend Seulamat, lalu `npx prisma generate` (jika pakai Prisma), `npm run build`.
2. `systemctl enable --now postgresql seulamat-backend`.
3. Dishub: buat venv backend, `pip install -r requirements.txt`, isi `.env`, jalankan uvicorn :8001 dan frontend :3000.
4. Salin `hermes/config.yaml` + `auth.json` ke `/root/.hermes/`, lalu jalankan `install.sh`.
