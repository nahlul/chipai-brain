# Chipai Vault — arsip cadangan terenkripsi

## Arsip aktif (v4)

File: `chipai-vault-2026-12-15.tar.gz.enc` — **28,6 MB**, 680 entri
Algoritma: AES-256-CBC + PBKDF2 (200.000 iterasi)
SHA-256 plaintext: `dd99a9b42c1d23b2d70b9e8e49dd027db864ec6e9da348b2b9e78bfe87c83f52`

Snapshot **15 Des 2026** — diambil sesudah migrasi 9router ke systemd dan sesudah
fallback chain Hermes dipasang. Ini baseline yang benar untuk reinstall.

Password TIDAK disimpan di repo. Ada di `/root/.chipai-vault-pass` (mode 600).
**Simpan juga di luar mesin** — tanpa password itu arsip 28 MB ini tidak berguna.

Arsip lama `chipai-vault-2026-12-14.tar.gz.enc` (v3) tetap disimpan sebagai cadangan
kedua. **Jangan** dipakai untuk restore Hermes: `config.yaml` di v3 masih menunjuk
`buatsimpel.id` langsung dan belum punya `fallback_providers` maupun `api_max_retries`.

## Isi arsip v4

### Hermes (otak)
- `hermes/config.yaml` — default model `hermes-chip`, base_url `https://9router.chiphoster.com/v1`,
  `api_max_retries: 1`, `fallback_providers: [buatsimple/deepseek-v4-flash-0731]`, provider `ada`
- `hermes/auth.json` — provider credentials + credential pool (9router, miaw, buatsimple, ada)
- `env/hermes.env` — seluruh environment Hermes (termasuk
  `HERMES_CUSTOM_9ROUTER_CHIPHOSTER_COM_1B20A2BB_API_KEY`,
  `HERMES_CUSTOM_BUATSIMPEL_ID_745BBE52_API_KEY`, `TELEGRAM_BOT_TOKEN`)
- `hermes/state.db` — database Hermes (sesi, FTS, index memory) 57 MB
- `hermes/sessions/` — transkrip percakapan mentah
- `hermes/cron/`, `hermes/skills/`, `hermes/memories/`, `hermes/install.sh`

### 9Router
- `9router/data.tar.gz` — isi `/root/.9router` tanpa `runtime/node_modules` & `logs`:
  `db/data.sqlite` (combo `hermes-chip`, koneksi BUAT-SIMPLE + VVIP-MIAW, 2 API key),
  `auth/cli-secret`, `jwt-secret`, `machine-id`, `model-catalog*.json`
- `deploy/systemd/9router.service` — unit systemd, npm global, listen :20128

### Deploy / server
- `deploy/cloudflared/` — `config.yml`, `cert.pem`, tunnel credentials (`.json`)
- `deploy/systemd/` — seulamat-backend, seulamat-web, tempmail-bot, cloudflared,
  cloudflared-update, pteroq, 9router
- `deploy/nginx/pterodactyl.conf`
- `deploy/mariadb/panel.sql` — dump database panel Pterodactyl
- `deploy/packages-installed.txt` — daftar paket apt
- `deploy/versions.txt` — node v26.12.1, npm 12.2.2, python 3.14.9, psql 14.25, 9router 0.6.2
- `deploy/pterodactyl/` — panel `.env`, wings `config.yml`, skrip ptero-setup, credentials
- `docker/portainer_data.tar.gz`, `docker/inspect.json` (arsip lama, referensi)
- `deploy/listening-ports.txt`, `crontab/root.crontab`, `scripts/root-scripts/`

### Auth
- `auth/ssh/` — private key ed25519 + config (wajib untuk `git push` setelah reinstall)
- `auth/tailscale/tailscaled.state`

### Aplikasi
- `seulamat/db/mudik_db.dump` (custom) + `mudik_db.sql` — 122 Kendaraan, 61 Rute, 4 User
- `seulamat/backend.env`, `admin-credentials`, `dbpass`, `uploads/`, `storage/`, `docs/`, `build/dist/`
- `chipai/env/` — `dishub-backend.env`, `dishub-frontend.env`, `paypal-addcard.env`,
  `tempmail-bot.env`, `checkin.admin_token`, `docgen.admin_token`
- `chipai/db/dishub-data/local_storage/` — gambar upload Trans Koetaradja
- `chipai/db/` — `docgen.db`, `checkins.db`, `data_halte_dishub.json`, `logos/`, `pdfs/`, `photos/`,
  `selectors.json`, `temp_mail.json`, `tempmail-last.json`

## Yang TIDAK ada di arsip

- `node_modules/`, `venv/`, `__pycache__` — install ulang dari lockfile / requirements.txt.
- Data MongoDB `trans_koetaradja` — **mongod tidak terpasang di mesin ini**; data runtime
  Mongo (user, pesan, bus_routes live) tidak bisa dipulihkan dari sini, hanya kode + JSON statis.
  Kalau nanti pindah ke home server, ambil dump Mongo dari sana.
- `/opt`, `/var/lib/pterodactyl` — panel sudah tidak dipakai aktif.

## Cara restore

```bash
# 1. dekripsi
openssl enc -d -aes-256-cbc -pbkdf2 -iter 200000 \
  -in chipai-vault-2026-12-15.tar.gz.enc \
  -out chipai-vault.tar.gz -pass pass:"<password dari /root/.chipai-vault-pass>"

# 2. cek integritas — harus dd99a9b42c1d23b2
sha256sum chipai-vault.tar.gz

# 3. ekstrak
rm -rf /root/restore && mkdir -p /root/restore
tar xzf chipai-vault.tar.gz -C /root/restore

# 4. kode sumber
git clone git@github.com:nahlul/chipai-brain.git /root/chipai-brain
git clone git@github.com:nahlul/project-seulamat-bush.git /root/project-seulamat-bush
# project Dishub & lainnya: repo chipai-projects (bila sudah dibuat)
```

### Restore Hermes

```bash
cp /root/restore/auth/ssh/{id_ed25519,id_ed25519.pub,config,known_hosts} /root/.ssh/
chmod 600 /root/.ssh/id_ed25519
cp /root/restore/env/hermes.env /root/.hermes/.env
cp /root/restore/hermes/{config.yaml,auth.json,state.db} /root/.hermes/
cp -a /root/restore/hermes/{cron,skills,memories,sessions} /root/.hermes/
bash /root/restore/hermes/install.sh     # atau installer resmi Hermes
```

Password vault sendiri (`/root/.chipai-vault-pass`) **tidak** ada di dalam arsip.
Catat di luar mesin sebelum wipe.

### Restore 9Router

```bash
npm i -g 9router@0.6.2                       # butuh Node >= 20
mkdir -p /root/.9router
tar xzf /root/restore/9router/data.tar.gz -C /root
cp /root/restore/deploy/systemd/9router.service /etc/systemd/system/
systemctl daemon-reload && systemctl enable --now 9router
# cek: curl -s localhost:20128/v1/models -H "Authorization: Bearer <apiKey>"
```

### Restore database

```bash
sudo -u postgres createdb mudik_db
sudo -u postgres pg_restore -d mudik_db /root/restore/seulamat/db/mudik_db.dump

mysql panel < /root/restore/deploy/mariadb/panel.sql   # kalau panel dipakai lagi
```

## Topologi live (dicatat 2026-12-15)

```
9router.chiphoster.com  -> cloudflared tunnel -> 127.0.0.1:20128 (9router.service)
                          provider utama Hermes (combo hermes-chip)
seulamat.chiphoster.com -> cloudflared tunnel -> 127.0.0.1:4173 (seulamat-web.service)
                                              -> 127.0.0.1:3100 (seulamat-backend.service)
                                              -> PostgreSQL mudik_db (user mudik_app)
panel.chiphoster.com    -> 127.0.0.1:80  (nginx / pterodactyl)
node.chiphoster.com     -> 127.0.0.1:8080 (wings)
checkin.chiphoster.com  -> consent-checkin (app :8085, unit consent-checkin.service)
```

## Catatan penting reinstall

- **Jangan** pakai miaw sebagai primary/fallback agent: endpoint miaw membuang field `tools`,
  agent jadi berhalusinasi. Hanya buatsimpel/9router yang tool-calling-nya benar.
- Combo 9router bergantung pada satu akun buatsimpel (kuota 25 juta token/hari). Saat kuota
  habis, Hermes failover ke `buatsimple` langsung — tetap akun yang sama. Solusi permanen:
  tambah connection tool-capable kedua sebagai member combo.
- `fallback_providers` dibaca ulang dari disk tiap turn; edit `config.yaml` tidak perlu restart gateway.
- SSH key `/root/.ssh/id_ed25519` = Deploy Key hanya untuk `chipai-brain`. Untuk repo baru
  (`chipai-projects`) perlu ditambahkan sebagai deploy key di repo itu, atau ganti dengan PAT.
