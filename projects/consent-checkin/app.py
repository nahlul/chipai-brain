"""
Consent-based Check-in & Network Diagnostic Service
Backend: FastAPI + SQLite + Static File Serving
Dibuat untuk Yang Mulia Nahlul oleh Chip AI (@aichip_frontbot)
"""

import os
import sys
import uuid
import base64
import sqlite3
import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import FastAPI, Request, HTTPException, Depends, Header, Query, status
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# --- KONFIGURASI ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PHOTOS_DIR = os.path.join(DATA_DIR, "photos")
STATIC_DIR = os.path.join(BASE_DIR, "static")
DB_PATH = os.path.join(DATA_DIR, "checkins.db")

os.makedirs(PHOTOS_DIR, exist_ok=True)
os.makedirs(STATIC_DIR, exist_ok=True)

# Admin Token: wajib dari env atau auto-generated tersimpan di data/.admin_token
TOKEN_FILE = os.path.join(DATA_DIR, ".admin_token")
def _load_or_create_token() -> str:
    env_tok = os.environ.get("ADMIN_TOKEN", "").strip()
    if env_tok:
        return env_tok
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "r", encoding="utf-8") as f:
            t = f.read().strip()
            if t:
                return t
    t = secrets.token_urlsafe(24)
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        f.write(t)
    os.chmod(TOKEN_FILE, 0o600)
    return t

ADMIN_TOKEN = _load_or_create_token()

# Inisialisasi Database SQLite
def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS checkins (
            id TEXT PRIMARY KEY,
            user_label TEXT NOT NULL,
            submission_seq INTEGER NOT NULL DEFAULT 1,
            client_ip TEXT NOT NULL,
            lat REAL,
            lon REAL,
            accuracy REAL,
            user_agent TEXT,
            photo_filename TEXT NOT NULL,
            consent_accepted INTEGER NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_user_label ON checkins (user_label)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON checkins (created_at)")
    conn.commit()
    conn.close()

init_db()

# --- APP FASTAPI ---
app = FastAPI(
    title="Consent Check-in & Network Diagnostic",
    description="Portal verifikasi identitas, diagnostik IP/lokasi, dan admin dashboard.",
    version="1.0.0"
)

# CORS: Izinkan akses dari domain/web admin berbeda jika dideploy terpisah
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- PYDANTIC SCHEMAS ---
class CheckinPayload(BaseModel):
    user_label: str = Field(..., min_length=1, max_length=100, description="Label atau ID pengguna, misal user:1")
    consent_accepted: bool = Field(..., description="Wajib disetujui pengguna secara transparan")
    lat: Optional[float] = None
    lon: Optional[float] = None
    accuracy: Optional[float] = None
    photo_data_url: str = Field(..., description="Data URL foto base64 (image/jpeg atau image/png)")

# --- AUTH HELPER UNTUK ADMIN ---
def verify_admin_token(
    x_admin_token: Optional[str] = Header(None, alias="X-Admin-Token"),
    token: Optional[str] = Query(None)
):
    provided = x_admin_token or token
    if not provided or not secrets.compare_digest(provided, ADMIN_TOKEN):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token admin tidak valid atau belum disertakan."
        )
    return True

def get_client_ip(request: Request) -> str:
    # Prioritaskan header proxy (Cloudflare, Nginx, dll.) jika ada
    cf_ip = request.headers.get("CF-Connecting-IP")
    if cf_ip:
        return cf_ip
    x_forwarded = request.headers.get("X-Forwarded-For")
    if x_forwarded:
        return x_forwarded.split(",")[0].strip()
    return request.client.host if request.client else "127.0.0.1"

# --- PUBLIC ENDPOINTS ---

@app.get("/api/ip")
def check_ip(request: Request):
    """Diagnostik IP publik client & User-Agent."""
    ip = get_client_ip(request)
    ua = request.headers.get("User-Agent", "Unknown")
    return {
        "status": "success",
        "client_ip": ip,
        "user_agent": ua,
        "server_time": datetime.now(timezone.utc).isoformat()
    }

@app.post("/api/checkin")
def submit_checkin(payload: CheckinPayload, request: Request):
    """
    Menerima pengiriman foto selfie kamera depan dan data lokasi dengan persetujuan eksplisit.
    Menghitung urutan pengiriman per user (misal user:1 mengirim data ke-2).
    """
    if not payload.consent_accepted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Persetujuan eksplisit wajib dicentang sebelum data dikirim."
        )

    # Validasi & decode foto base64
    if "," in payload.photo_data_url:
        header_part, data_part = payload.photo_data_url.split(",", 1)
    else:
        header_part, data_part = "", payload.photo_data_url

    try:
        photo_bytes = base64.b64decode(data_part)
    except Exception:
        raise HTTPException(status_code=400, detail="Format data foto base64 tidak valid.")

    if len(photo_bytes) > 10 * 1024 * 1024:  # Maksimal 10MB
        raise HTTPException(status_code=400, detail="Ukuran foto melebihi batas 10MB.")

    # Deteksi ekstensi file sederhana
    ext = "jpg"
    if "image/png" in header_part or photo_bytes.startswith(b"\x89PNG"):
        ext = "png"

    record_id = str(uuid.uuid4())
    filename = f"{record_id}.{ext}"
    filepath = os.path.join(PHOTOS_DIR, filename)

    with open(filepath, "wb") as f:
        f.write(photo_bytes)

    client_ip = get_client_ip(request)
    user_agent = request.headers.get("User-Agent", "Unknown")
    created_at = datetime.now(timezone.utc).isoformat()

    # Hitung jumlah submission sebelumnya dari user_label ini
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM checkins WHERE user_label = ?", (payload.user_label,))
    existing_count = cur.fetchone()[0]
    submission_seq = existing_count + 1

    cur.execute("""
        INSERT INTO checkins (
            id, user_label, submission_seq, client_ip, lat, lon,
            accuracy, user_agent, photo_filename, consent_accepted, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        record_id, payload.user_label, submission_seq, client_ip,
        payload.lat, payload.lon, payload.accuracy, user_agent,
        filename, 1 if payload.consent_accepted else 0, created_at
    ))
    conn.commit()
    conn.close()

    return {
        "status": "success",
        "message": f"Data berhasil diterima untuk {payload.user_label}",
        "record_id": record_id,
        "user_label": payload.user_label,
        "submission_seq": submission_seq,
        "created_at": created_at
    }

# --- ADMIN ENDPOINTS (DIPROTEKSI TOKEN) ---

@app.get("/api/admin/records")
def list_records(
    limit: int = Query(50, ge=1, le=200),
    user_filter: Optional[str] = Query(None),
    _: bool = Depends(verify_admin_token)
):
    """Mengambil daftar riwayat check-in yang dikirim client."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if user_filter:
        cur.execute("""
            SELECT * FROM checkins
            WHERE user_label LIKE ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (f"%{user_filter}%", limit))
    else:
        cur.execute("""
            SELECT * FROM checkins
            ORDER BY created_at DESC
            LIMIT ?
        """, (limit,))

    rows = cur.fetchall()
    results = []
    for r in rows:
        results.append({
            "id": r["id"],
            "user_label": r["user_label"],
            "submission_seq": r["submission_seq"],
            "client_ip": r["client_ip"],
            "lat": r["lat"],
            "lon": r["lon"],
            "accuracy": r["accuracy"],
            "user_agent": r["user_agent"],
            "photo_url": f"/api/admin/photos/{r['photo_filename']}",
            "created_at": r["created_at"]
        })
    conn.close()
    return {"status": "success", "total": len(results), "records": results}

@app.get("/api/admin/stats")
def get_stats(_: bool = Depends(verify_admin_token)):
    """Statistik agregat untuk admin dashboard."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*), COUNT(DISTINCT user_label), COUNT(DISTINCT client_ip) FROM checkins")
    total_records, unique_users, unique_ips = cur.fetchone()
    conn.close()
    return {
        "total_records": total_records,
        "unique_users": unique_users,
        "unique_ips": unique_ips
    }

@app.get("/api/admin/photos/{filename}")
def serve_photo(filename: str, _: bool = Depends(verify_admin_token)):
    """Menyajikan file foto hanya untuk admin terverifikasi."""
    clean_name = os.path.basename(filename)
    filepath = os.path.abspath(os.path.join(PHOTOS_DIR, clean_name))
    if not filepath.startswith(os.path.abspath(PHOTOS_DIR) + os.sep) or not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="Foto tidak ditemukan.")
    return FileResponse(filepath)

@app.delete("/api/admin/records/{record_id}")
def delete_record(record_id: str, _: bool = Depends(verify_admin_token)):
    """Hapus satu record dan file fotonya."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT photo_filename FROM checkins WHERE id = ?", (record_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Record tidak ditemukan.")

    filename = row[0]
    filepath = os.path.join(PHOTOS_DIR, filename)
    if os.path.exists(filepath):
        try:
            os.remove(filepath)
        except OSError:
            pass

    cur.execute("DELETE FROM checkins WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()
    return {"status": "success", "message": f"Record {record_id} berhasil dihapus."}

# --- STATIC FILES & WEB ROUTING ---

@app.get("/", response_class=HTMLResponse)
def index_page():
    path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h1>Client Check-in Portal</h1>")

@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    path = os.path.join(STATIC_DIR, "admin.html")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse("<h1>Admin Results Dashboard</h1>")

# Mount seluruh static assets jika ada file tambahan (css/js/favicon)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

if __name__ == "__main__":
    import uvicorn
    print(f"[*] Menjalankan Consent Check-in Portal di port 8085...")
    print(f"[*] Admin Token default: {ADMIN_TOKEN}")
    uvicorn.run("app:app", host="0.0.0.0", port=8085, reload=False)
