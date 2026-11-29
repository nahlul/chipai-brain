---
name: local-stack-bringup
description: "Run a repo's backend, frontend and DB; give access links."
version: 1.1.0
author: Chip AI
license: MIT
metadata:
  hermes:
    tags: [deployment, localhost, fastapi, express, prisma, react, vite, mongodb, postgres, devops]
---

# Local Stack Bringup

Stand up an already-written project (backend + frontend + database) on this machine and hand the user working access links. The deliverable is a verified URL that returns 200 — not a description of how to start things.

## When to Use
- The user points you to a repository or directory and asks to run/turn on/bring up the backend, frontend, and database locally or on a VPS.
- The user requests live public or local access URLs for an app stack.
- Multi-tier apps with a Python/Node backend, React/Next/Vite frontend, and local MongoDB/Postgres.
- A second or third stack on a host that already runs one — each gets its own ports and its own unit names.

## Procedure

### 1. Read the repo before starting anything
- Inspect the project tree using `search_files` (target `files`); read `README.md`, `INSTALLATION_GUIDE.md`, `FILE_STRUCTURE.md`, any `deploy-*.sh`, and the frontend `package.json` scripts.
- Find the vars the backend needs by reading its config usage directly (`os.environ[...]` / `os.environ.get(...)` in the entrypoint). Those names are authoritative; docs drift.
- Identify the real frontend dir. Repos often ship several near-identical UI folders (e.g. `frontend/`, `dashboard-admin/`, `tampilan-utama/`) with the same `package.json`. Pick the one the docs name as the main app; do not install all of them.

### 2. Inventory the runtime, probe what is missing
- One call: `node -v; npm -v; python3 --version; which mongod; which docker`.
- Check the firewall and the bind address before assuming a port is blocked: `ufw status; iptables -L -n | head; ss -ltnp`.
- Get the public IP with `curl -4 -s ifconfig.me`. Ask for IPv4 explicitly — plain `ifconfig.me` may answer with an address the network does not route.
- Read `ss -ltnp` before choosing ports. A host already running one stack has 3000/8001/8080 taken; give each new stack its own pair (e.g. backend 3100, frontend 5273) and use those same numbers in `.env`, the unit files, and the links you hand back. Two services on one port means the second never binds and `Restart=always` loops silently.

### 3. Database
- Take the engine from the schema, not the README prose: `datasource provider` in `backend/prisma/schema.prisma`, `MONGO_URL`/`DATABASE_URL` in the entrypoint, `motor`/`pymongo`/`pg`/`prisma` in the dependency file. READMEs name the wrong engine on copied projects.
- **MongoDB** is not in the Ubuntu 24.04 (noble) apt archive. Install from MongoDB's own repository using the **jammy** suite — the noble package list is empty:
  ```bash
  curl -fsSL https://www.mongodb.org/static/pgp/server-7.0.asc | gpg -o /usr/share/keyrings/mongodb-server-7.0.gpg --dearmor --yes
  echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg ] https://repo.mongodb.org/apt/ubuntu jammy/mongodb-org/7.0 multiverse" | tee /etc/apt/sources.list.d/mongodb-org-7.0.list
  apt-get update && apt-get install -y mongodb-org
  systemctl start mongod
  ```
- Verify with `ss -ltnp | grep 27017` — the service can report running before it is actually listening.
- **PostgreSQL** is in the Ubuntu archive: `apt-get install -y postgresql postgresql-contrib`, then `systemctl enable --now postgresql`, then confirm `ss -ltnp | grep 5432`. It enables before it binds, same as above.
- Create the role and database as `postgres`, generating the password in-shell and never echoing it:
  ```bash
  DBPASS=$(openssl rand -hex 16)
  sudo -u postgres psql -c "CREATE ROLE app LOGIN PASSWORD '$DBPASS';"   # ALTER ROLE ... if it already exists
  sudo -u postgres psql -tAc "SELECT 1 FROM pg_database WHERE datname='app_db'" | grep -q 1 || sudo -u postgres createdb -O app app_db
  printf '%s\n' "$DBPASS" > /root/.<project>-dbpass && chmod 600 /root/.<project>-dbpass
  ```
  Interpolate that value into `DATABASE_URL` when writing `.env`. Report the database name and role; never print the password.
- Check how the backend seeds itself (a `seed_*.py` reading from a `data/` dir) before hand-inserting anything. Most seed on startup and re-seed on data change, so writing rows by hand just fights the seeder. When adding admin CRUD over a seeded collection, change that startup seeder to run only when the collection is empty (`count == 0`); otherwise backend restarts silently overwrite admin edits.
- If the repo has **no** seeder, the app boots against empty tables and every screen looks broken. Read the test file (`test/*.test.ts`, `smoke.test.ts`) for the exact model shape the code expects — role literals, required unique fields, defaults — then seed a minimum through the ORM: one admin user plus one or two domain rows is enough to prove the screens render. Print the email you created, never the hash.

### 4. Python backend
- `python3 -m venv venv && venv/bin/pip install -r requirements_runtime.txt` (prefer the slim `*_runtime.txt` over a fat pinned `requirements.txt` when both exist — the fat one usually pins a resolver-era mess).
- Write `.env` from the repo's `.env.example`, filling every var the entrypoint read needs. Keep it plain `KEY=value`, one per line, no quotes — a unit's `EnvironmentFile=` reads it literally.
- `CORS_ORIGINS` must include the **public** `http://<ip>:<port>` origin of the frontend, not just `localhost`. Otherwise the browser's fetch fails while curl succeeds, which is the confusing part. If the app sends cookies, list explicit origins; browsers reject a wildcard on credentialed requests.

### 4b. Node backend (Express / TS / Prisma and friends)
- `npm install` in the backend dir, then `npx prisma generate`. The generated client is imported at startup — skipping it fails at boot, not at install, and the error reads like a missing module.
- Sync the schema with `npx prisma db push --skip-generate` for a fresh database. It creates tables with no migration history, which is what a bringup wants; do not run `migrate deploy` against a database that has no `prisma/migrations` folder.
- These entrypoints usually validate env with a `zod` schema parsed at import (`z.object({...}).parse(process.env)`): a missing var or one below its `min()` floor throws before the server binds. Read that schema and satisfy every field — a `JWT_SECRET`-style field commonly demands `min(16)`.
- Serve TS directly for a dev bringup: `ExecStart=/usr/bin/npx tsx src/server.ts` plus `EnvironmentFile=/root/<project>/backend/.env` in the unit. No build step needed.

### 5. Frontend
- `npm install` (use npm when the manager you have is the one with the committed lockfile; a `yarn.lock` with yarn absent is not worth installing yarn for).
- Point the frontend's API base URL at the public IP, not `localhost`, and keep the API client's hostname aligned when testing via loopback (e.g. rewrite `localhost`/`127.0.0.1` API bases to `window.location.hostname` on dev ports). Opening a cookie-authenticated (`withCredentials`, `SameSite=Lax`) SPA on `127.0.0.1` while `REACT_APP_*` points to the public IP causes cross-host cookie drops (`401 Not authenticated` right after login). `REACT_APP_*` values are inlined at start/build, so a `.env` edit only takes effect after a rebuild/restart.
- Create-React-App served on an IP or behind a proxy needs all three: `HOST=0.0.0.0` (bind all interfaces), `DANGEROUSLY_DISABLE_HOST_CHECK=true` (CRA rejects unknown host headers otherwise), `WDS_SOCKET_PORT=0` (stops the HMR socket pointing at the wrong port).
- **Vite** needs `npx vite --host 0.0.0.0 --port <p>` — `--host` is not implied, so the plain `npm run dev` (`vite --host 0.0.0.0` in the script) is what to check for. When `vite.config.ts` carries a proxy (`proxy: {'/api': {target: process.env.API_PROXY_TARGET || 'http://127.0.0.1:<other>'}}`), pass the real backend port as `API_PROXY_TARGET` in the unit's `Environment=`; the hardcoded fallback usually points at a port nothing is listening on.
- Prefer the dev-server proxy over an absolute API base URL when the frontend offers one: leave `VITE_API_BASE_URL` **empty** so every call is same-origin `/api`. That removes CORS from the equation entirely and keeps working from the public IP with no extra allow-list entries.
- Always check and verify that the backend's token secret (`JWT_SECRET` or equivalent) is defined and non-empty in `.env` before testing login flows. Many FastAPI/Node frameworks fail with opaque HTTP 500 (`Login failed`) at login time rather than at boot if the secret is unset.

### 6. Keep services alive with systemd, not a background shell
A process launched from a background shell call dies with the session. Write real unit files instead, then `systemctl daemon-reload && systemctl enable --now <units>` so they come back after a reboot.
- File tools refuse to write unit files directly; write them from the terminal with a heredoc (`cat > <unit path> <<'EOF'`).
- Backend unit: `After=network.target mongod.service`, `EnvironmentFile=<abs path to .env>`, `ExecStart=<abs venv path>/bin/python -m uvicorn server:app --host 0.0.0.0 --port <p>`, `Restart=always`, `RestartSec=3`.
- Frontend unit: `Environment=` lines for `PORT`, `HOST`, `BROWSER=none`, and the CRA flags above — the dev server does not pick these up from the app's `.env`.
- Starter units to copy: `templates/backend.service` and `templates/frontend-dev.service` — substitute the placeholder paths and ports rather than writing units from scratch.

### 7. Verify, from the outside
- Probe the *public* IP, not just loopback: `curl -s -o /dev/null -w "%{http_code}\n" http://<ip>:3000/` and `curl -s http://<ip>:8001/api/`. Loopback-only 200s prove nothing about bind address or firewall.
- Enumerate the API surface from `curl -s http://127.0.0.1:<port>/openapi.json` and pull the `/api/...` paths out of it, rather than guessing route names.
- A CRA dev container reports `activating` for as long as it compiles. Judge readiness by `ss -ltnp` plus a 200 from curl, never by `is-active` alone.
- Prove the whole chain with one auth call through the **frontend** origin, not the backend port: `curl -s -X POST http://127.0.0.1:<frontend>/api/auth/login -H 'Content-Type: application/json' -d '{"email":"...","password":"..."}'` returning a token proves proxy → backend → DB → hash → token in one shot. A 200 from `/health` alone proves none of that.
- Report to the user: frontend URL, API URL, `/docs` URL, DB name, and an explicit note when the frontend is still a dev server rather than a production build with TLS.
- When the app calls browser secure-context APIs (`navigator.geolocation`, `mediaDevices`, `clipboard`), test the flow on `http://127.0.0.1:<port>` (which browsers treat as a secure context) and warn the user that plain `http://<public-ip>:<port>` forces `window.isSecureContext === false`, causing browsers to fail `getCurrentPosition()` with `PERMISSION_DENIED` (`Only secure origins are allowed`) without showing a permission prompt until served over HTTPS/TLS.

## Pitfalls

- **Do not `pkill -f <pattern>` in a compound command that also contains that text.** The heredoc, log path, or comment further down the same command matches, and the shell kills its own session (exit -15 / SIGTERM, with half the intended work undone and the units never written). To free a port before rewriting a unit, `systemctl stop <units>` — otherwise resolve the PID from `ss -ltnp` and `kill <pid>` from a command that contains no matching text.
- Clone the repository straight to its final service path (`/root/<project>`) and install there. Installing inside a scratch clone and then copying `node_modules`/`venv` across doubles the work and leaves two diverging copies of the app.
- Do not stop at `systemctl is-active` — confirm the port with `ss -ltnp | grep -E '<ports>'`. Services report running-but-unbound more often than the status suggests.
- Create the venv at the project's own path and reference that absolute path in the unit's `ExecStart`; a unit cannot source `activate`.
- Re-running a failing start in a loop hides the real cause. Read the unit's journal for the actual error before restarting again.
- **Orphaned dev-server children silently hold the port across restarts.** Restarting a systemd unit wrapping `npm start` / `craco` / `vite` can leave the child Node server listening, causing the unit to exit (`Something is already running on port ...`) while stale pre-edit code stays live. Check `journalctl -u <unit> -n 30` and `ss -ltnp | grep <port>`, then kill the orphaned listener PID before restarting the unit.
- When the user asks for access links, hand over links plus a plain status list, in the language they write in. Do not paste startup commands as the deliverable.
- Persist the delivered links and the stack's config facts (ports, DB name, non-obvious env contract) to the project's existing memory or notes file, and commit the record when the repo uses git; a later bringup should not have to re-derive the setup.

## Second bringup (stack already exists)
Before reinstalling anything, check whether it is merely stopped:
`systemctl is-enabled <units>; systemctl status <units> | head -5; ss -ltnp | grep -E '<ports>'`.
If the units exist, restart them instead of reinstalling — reinstalling a database or rerunning `npm install` on a live stack costs time and risks a partial upgrade.
