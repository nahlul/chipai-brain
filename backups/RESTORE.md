# Chipai Vault — arsip cadangan terenkripsi

File: `chipai-vault-2026-12-14.tar.gz.enc`
Algoritma: AES-256-CBC + PBKDF2 (200.000 iterasi).
SHA-256 plaintext (v2): `a8a9f2330798b760f67567e9b49b1b02734702f9ac2851439ceef2c78616b726`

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
- `auth/ssh/` — private key ed25519 + config SSH (wajib untuk push/pull repo setelah reinstall)
- `auth/tailscale/` — state tailscaled + profil node
- `deploy/mariadb/panel.sql` — dump database panel Pterodactyl
- `deploy/pterodactyl/` — panel `.env`, wings `config.yml`, skrip ptero-setup, `/var/lib/pterodactyl`
- `docker/9router_data.tar.gz`, `docker/portainer_data.tar.gz`, `docker/inspect.json`
- `crontab/root.crontab`, `scripts/root-scripts/`
- `hermes/` — config.yaml, auth.json, cron, skills, memories (DAILY_NOTES.md), install.sh

## Cara restore

```bash
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -in chipai-vault-2026-12-14.tar.gz.enc \
  -out chipai-vault.tar.gz -pass pass:'<PASSWORD>'

# cek integritas
sha256sum chipai-vault.tar.gz   # harus a8a9f233...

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

## Temuan saat audit (2026-12-14)

- **MongoDB tidak terpasang / tidak berjalan** di mesin ini (`mongod` tidak ada, port 27017 kosong).
  Artinya backend Dishub (`MONGO_URL=mongodb://127.0.0.1:27017`) belum bisa hidup sampai MongoDB
  + data `trans_koetaradja` dipulihkan dari mesin lain. Tidak ada data Mongo yang bisa dibackup dari sini.
- Dishub/docgen/consent-checkin tidak punya unit systemd aktif — dijalankan manual.
- Layanan aktif: postgresql, mariadb, nginx, cloudflared, seulamat-backend, seulamat-web, tempmail-bot, redis, docker (portainer, 9router), pteroq, wings.
- SSH key di `/root/.ssh/id_ed25519` = kunci push ke GitHub; tanpa ini reinstall tidak bisa `git push`.
