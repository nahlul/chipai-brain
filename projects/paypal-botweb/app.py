"""API + dashboard web untuk tool tambah kartu PayPal.

Semua endpoint (kecuali /health dan halaman statis) butuh API key:
  header  X-API-Key: pk_...
  atau    ?key=pk_...

Key admin bisa membuat/menonaktifkan key lain lewat /api/keys.
"""

from __future__ import annotations

import os
import secrets
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import db
import worker

PROJECT_ROOT = Path(__file__).resolve().parent
STATIC = PROJECT_ROOT / "static"
DATA = PROJECT_ROOT / "data"
DATA.mkdir(exist_ok=True)
MASTER_FILE = DATA / ".agent_key"

app = FastAPI(title="PayPal Bot-Web", version="1.0.0", docs_url="/api/docs", redoc_url=None)


# ------------------------------------------------------------------ master key


def master_key() -> str:
    env = os.getenv("AGENT_API_KEY", "").strip()
    if env:
        return env
    if MASTER_FILE.exists():
        raw = MASTER_FILE.read_text(encoding="utf-8").strip()
        if raw:
            return raw
    key = "pk_" + secrets.token_urlsafe(32)
    MASTER_FILE.write_text(key, encoding="utf-8")
    MASTER_FILE.chmod(0o600)
    return key


AGENT_KEY = master_key()


# ------------------------------------------------------------------ auth


def _extract_key(api_key: str | None, key_q: str | None, request: Request) -> str:
    candidate = (api_key or key_q or request.cookies.get("pk") or "").strip()
    return candidate


def whoami(request: Request,
           api_key: str | None = Header(default=None, alias="X-API-Key"),
           key: str | None = Query(default=None)) -> dict:
    candidate = _extract_key(api_key, key, request)
    if not candidate:
        raise HTTPException(401, "API key belum dikirim (header X-API-Key atau ?key=)")
    if secrets.compare_digest(candidate, AGENT_KEY):
        return {"name": "agent", "role": "admin"}
    row = db.get_key(candidate)
    if not row or not row["active"]:
        raise HTTPException(403, "API key tidak valid atau nonaktif")
    db.touch_key(candidate)
    return {"name": row["name"], "role": row["role"]}


def admin_only(user: dict = Depends(whoami)) -> dict:
    if user["role"] != "admin":
        raise HTTPException(403, "butuh key admin")
    return user


# ------------------------------------------------------------------ model


class CardJob(BaseModel):
    email: str = Field(..., description="email akun PayPal")
    password: str = Field(..., description="password akun PayPal")
    cc: str = Field(..., description="nomor kartu")
    exp: str = Field(..., description="MM/YY")
    cvv: str = Field(..., description="3-4 digit")
    holder: str = Field("", description="nama pemilik kartu (opsional)")


class KeyIn(BaseModel):
    name: str
    role: str = "user"


# ------------------------------------------------------------------ umum


@app.get("/health")
def health() -> dict:
    return {"ok": True, "service": "paypal-botweb", "telegram": worker.tg_status()["state"]}


@app.get("/", response_class=HTMLResponse)
def index() -> Any:
    page = STATIC / "index.html"
    if not page.exists():
        return HTMLResponse("<h1>Dashboard belum terpasang</h1>", status_code=500)
    return FileResponse(page)


@app.get("/api/me")
def me(user: dict = Depends(whoami)) -> dict:
    return user


# ------------------------------------------------------------------ temp mail


@app.post("/api/tempmail/new")
def tempmail_new(user: dict = Depends(whoami)) -> dict:
    try:
        address = worker.make_address()
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"gagal membuat alamat: {exc}") from exc
    return {"email": address}


@app.get("/api/tempmail/{address}/messages")
def tempmail_messages(address: str, limit: int = Query(20, le=50),
                      user: dict = Depends(whoami)) -> dict:
    try:
        mails = worker.inbox(address, limit=limit)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"gagal baca inbox: {exc}") from exc
    summary = [
        {
            "id": m.get("id"),
            "from": m.get("from") or m.get("sender"),
            "subject": m.get("subject"),
            "received_at": m.get("received_at") or m.get("created_at"),
        }
        for m in mails
    ]
    return {"email": address, "count": len(summary), "messages": summary}


@app.get("/api/tempmail/{address}/code")
def tempmail_code(address: str, timeout: int = Query(120, ge=5, le=600),
                  user: dict = Depends(whoami)) -> dict:
    code = worker.latest_code(address, timeout=timeout)
    return {"email": address, "code": code, "found": bool(code)}


# ------------------------------------------------------------------ telegram


@app.get("/api/telegram/status")
def telegram_status(user: dict = Depends(whoami)) -> dict:
    return worker.tg_status()


@app.post("/api/telegram/connect")
def telegram_connect(minutes: int = Query(10, ge=1, le=30),
                     user: dict = Depends(whoami)) -> dict:
    return worker.tg_connect(minutes=minutes)


@app.get("/tg/qr.png")
def telegram_qr() -> Any:
    path = DATA / "tg_qr.png"
    if not path.exists():
        raise HTTPException(404, "QR belum dibuat — panggil /api/telegram/connect")
    return FileResponse(path, media_type="image/png", headers={"Cache-Control": "no-store"})


# ------------------------------------------------------------------ jobs


@app.post("/api/jobs")
def create_job(payload: CardJob, user: dict = Depends(whoami)) -> dict:
    job_id = worker.submit(
        source="web", owner=user["name"], email=payload.email.strip(),
        password=payload.password, cc=payload.cc, exp=payload.exp,
        cvv=payload.cvv, holder=payload.holder,
    )
    return {"id": job_id, "status": "QUEUED", "job_url": f"/api/jobs/{job_id}"}


@app.get("/api/jobs")
def jobs(limit: int = Query(50, le=200), user: dict = Depends(whoami)) -> dict:
    rows = db.list_jobs(None if user["role"] == "admin" else user["name"], limit=limit)
    return {"count": len(rows), "jobs": [_public(r) for r in rows]}


@app.get("/api/jobs/{job_id}")
def job_detail(job_id: str, user: dict = Depends(whoami)) -> dict:
    row = db.get_job(job_id)
    if not row:
        raise HTTPException(404, "job tidak ditemukan")
    if user["role"] != "admin" and row["owner"] != user["name"]:
        raise HTTPException(403, "job milik key lain")
    return {**_public(row), "events": db.job_events(job_id)}


def _public(row: dict) -> dict:
    return {
        "id": row["id"],
        "email": row["email"],
        "card_last4": row["card_last4"],
        "status": row["status"],
        "step": row["step"],
        "reason": row["reason"],
        "subject": row["source"],
        "owner": row["owner"],
        "created": row["created"],
        "updated": row["updated"],
    }


# ------------------------------------------------------------------ keys (admin)


@app.get("/api/keys")
def keys_list(user: dict = Depends(admin_only)) -> dict:
    rows = [
        {k: r[k] for k in ("id", "name", "role", "active", "created", "last_used")}
        | {"key_masked": r["key"][:8] + "…" + r["key"][-4:]}
        for r in db.list_keys()
    ]
    return {"count": len(rows), "keys": rows}


@app.post("/api/keys")
def keys_create(payload: KeyIn, user: dict = Depends(admin_only)) -> dict:
    try:
        row = db.create_key(payload.name.strip(), payload.role)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(400, f"gagal membuat key: {exc}") from exc
    return {"name": row["name"], "role": row["role"], "key": row["key"]}


@app.post("/api/keys/{name}/disable")
def keys_disable(name: str, user: dict = Depends(admin_only)) -> dict:
    return {"ok": db.set_key_active(name, False)}


@app.post("/api/keys/{name}/enable")
def keys_enable(name: str, user: dict = Depends(admin_only)) -> dict:
    return {"ok": db.set_key_active(name, True)}


@app.delete("/api/keys/{name}")
def keys_delete(name: str, user: dict = Depends(admin_only)) -> dict:
    return {"ok": db.delete_key(name)}


# ------------------------------------------------------------------ static


if STATIC.exists():
    app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.exception_handler(HTTPException)
def http_error(request: Request, exc: HTTPException) -> JSONResponse:
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.on_event("startup")
def _startup() -> None:
    worker.start_worker()
