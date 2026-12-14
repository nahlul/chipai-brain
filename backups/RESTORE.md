# Chipai Vault — arsip cadangan terenkripsi

File: `chipai-vault-2026-12-14.tar.gz.enc`
Algoritma: AES-256-CBC + PBKDF2 (200.000 iterasi).
SHA-256 plaintext (v2): `c9faf6519cdf978fe5e5fbfa07b0388cd33b2c6648b060414cdaa37fb4aa26d4`

Password TIDAK disimpan di repo (repo ini publik). Password diserahkan langsung
ke Yang Mulia Nahlul via chat dan disimpan di `/root/.chipai-vault-pass` (mode 600)
pada mesin lama.

## Isi arsip

- `seulamat/db/mudik_db.dump` — PostgreSQL custom dump DB Seulamat Bush (58 TOC entries)
- `seulamat/db/mudik_db.sql` — dump SQL polos sebagai cadangan kedua
- `seulamat/build/dist/` — hasil build frontend yang sedang disajikan seulamat.chiphoster.com
- `seulamat/backend.env`, `seulamat/uploads/`, `seulamat/storage/`, `seulamat/docs/`
- `seulamat/admin-credentials`, `seulamat/dbpass`
- `chipai/env/*` — .env Dishub (backend/frontend), paypal-addcard, tempmail-bot, admin token
- `chipai/db/*` — docgen.db, checkins.db, data halte Dishub, PDF/docgen assets
- `env/hermes.env` — seluruh environment Hermes (API key provider, Telegram bot token)
- `deploy/cloudflared/` — config tunnel, cert.pem, kredensial tunnel (seulamat/panel/node.chiphoster.com)
- `deploy/systemd/` — unit seulamat-backend, seulamat-web, tempmail-bot, cloudflared
- `deploy/packages-installed.txt` — daftar paket apt terpasang
- `hermes/` — config.yaml, auth.json, cron, skills, memories (DAILY_NOTES.md), install.sh

## Cara restore

```bash
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -in chipai-vault-2026-12-14.tar.gz.enc \
  -out chipai-vault.tar.gz -pass pass:'<PASSWORD>'

# cek integritas
sha256sum chipai-vault.tar.gz   # harus c9faf651...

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

## Topologi live (dicatat 2026-12-14)

```
seulamat.chiphoster.com
  Cloudflare  ->  cloudflared tunnel (22d2386b-...)
              ->  127.0.0.1:4173  seulamat-web.service (node serve.mjs, DIST_DIR=frontend/dist)
              ->  127.0.0.1:3100  seulamat-backend.service (tsx src/server.ts)
              ->  PostgreSQL  mudik_db (user mudik_app)
panel.chiphoster.com -> 127.0.0.1:80 (nginx/pterodactyl)
node.chiphoster.com  -> 127.0.0.1:8080 (wings)
```
