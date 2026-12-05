"""
Database layer & serial numbering for DocForge Portal (SQLite).
"""

import os
import json
import uuid
import sqlite3
import secrets
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Mode desktop: arahkan penyimpanan ke folder pengguna lewat env DOCFORGE_DATA_DIR
DATA_DIR = os.environ.get("DOCFORGE_DATA_DIR") or os.path.join(BASE_DIR, "data")
LOGOS_DIR = os.path.join(DATA_DIR, "logos")
PHOTOS_DIR = os.path.join(DATA_DIR, "photos")
PDFS_DIR = os.path.join(DATA_DIR, "pdfs")
DB_PATH = os.path.join(DATA_DIR, "docgen.db")
TOKEN_FILE = os.path.join(DATA_DIR, ".admin_token")
if os.environ.get("DOCFORGE_TOKEN_FILE"):
    TOKEN_FILE = os.environ["DOCFORGE_TOKEN_FILE"]

for d in (DATA_DIR, LOGOS_DIR, PHOTOS_DIR, PDFS_DIR):
    os.makedirs(d, exist_ok=True)


def load_or_create_token() -> str:
    env_tok = os.environ.get("ADMIN_TOKEN", "").strip()
    if env_tok:
        return env_tok
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE, "r", encoding="utf-8") as f:
            tok = f.read().strip()
            if tok:
                return tok
    tok = secrets.token_urlsafe(24)
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        f.write(tok)
    os.chmod(TOKEN_FILE, 0o600)
    return tok


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


DEFAULT_PROFILES = {
    "akademik": {
        "name": "Universitas Nusantara Digital",
        "unit": "Fakultas Sains & Teknologi · Biro Akademik",
        "code": "UND-FST",
        "address": "Jl. Pendidikan Raya No. 10, Kec. Kota Baru, Indonesia 30126",
        "contact": "Telp. (0711) 352-104 · akademik@univ-nusantara.ac.id · www.univ-nusantara.ac.id",
        "signer_name": "Dr. Hendra Wijaya, M.Kom.",
        "signer_title": "Dekan Fakultas Sains & Teknologi",
        "signer_id": "NIP. 197804122005011003",
        "bank_info": "Bank Mandiri Virtual Account · No. Rek: 112-00-0987654-3 a.n. Bendahara Penerimaan UND",
        "logo_filename": ""
    },
    "sertifikat": {
        "name": "Lembaga Pelatihan & Inovasi Teknologi",
        "unit": "Divisi Pengembangan Kompetensi & Sertifikasi",
        "code": "LPIT",
        "address": "Gedung Inovasi Lt. 3, Jl. Merdeka Barat No. 45",
        "contact": "sertifikasi@lpit.or.id · www.lpit.or.id",
        "signer_name": "Ir. Ahmad Fauzi, M.T.",
        "signer_title": "Ketua Panitia / Direktur Program",
        "signer_id": "ID. REG-2026-0091",
        "bank_info": "",
        "logo_filename": ""
    },
    "bisnis": {
        "name": "PT Solusi Digital Nusantara",
        "unit": "Software Engineering & Cloud Infrastructure",
        "code": "SDN",
        "address": "Menara Digital Lt. 7, Jl. Jenderal Sudirman Kav. 88",
        "contact": "Telp. (021) 5091-2200 · finance@solusidigital.id · NPWP: 09.123.456.7-011.000",
        "signer_name": "Nahlul Warsidi",
        "signer_title": "Direktur Utama",
        "signer_id": "DIR-001",
        "bank_info": "Bank BCA · No. Rek: 8010-4455-99 a.n. PT Solusi Digital Nusantara",
        "logo_filename": ""
    }
}

DOC_META = {
    "skak": {"category": "akademik", "code": "SKAK", "label": "Surat Keterangan Aktif Kuliah"},
    "transkrip": {"category": "akademik", "code": "TRK", "label": "Transkrip Nilai Akademik"},
    "kuitansi_akademik": {"category": "akademik", "code": "KWT-AK", "label": "Kuitansi Pembayaran UKT/SPP"},
    "sertifikat": {"category": "sertifikat", "code": "CERT", "label": "Sertifikat Kegiatan / Pelatihan"},
    "idcard": {"category": "sertifikat", "code": "IDC", "label": "Kartu Identitas / ID Card"},
    "invoice": {"category": "bisnis", "code": "INV", "label": "Invoice / Faktur Tagihan"},
    "kuitansi_bisnis": {"category": "bisnis", "code": "KWT", "label": "Kuitansi Pembayaran Resmi"},
    "penawaran": {"category": "bisnis", "code": "SPH", "label": "Surat Penawaran Harga"},
}


def init_db():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS institution_profiles (
            profile_key TEXT PRIMARY KEY,
            data_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id TEXT PRIMARY KEY,
            serial_number TEXT UNIQUE NOT NULL,
            doc_type TEXT NOT NULL,
            category TEXT NOT NULL,
            title TEXT NOT NULL,
            recipient_name TEXT NOT NULL,
            recipient_id TEXT,
            issuer_name TEXT NOT NULL,
            payload_json TEXT NOT NULL,
            profile_json TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            pdf_filename TEXT,
            status TEXT NOT NULL DEFAULT 'VALID',
            revoked_reason TEXT,
            revoked_at TEXT,
            issued_at TEXT NOT NULL,
            reissued_from TEXT
        )
    """)
    cur.execute("CREATE INDEX IF NOT EXISTS idx_docs_serial ON documents (serial_number)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_docs_type ON documents (doc_type)")
    cur.execute("CREATE INDEX IF NOT EXISTS idx_docs_issued ON documents (issued_at)")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS serial_counters (
            counter_key TEXT PRIMARY KEY,
            last_seq INTEGER NOT NULL DEFAULT 0
        )
    """)

    now = datetime.now(timezone.utc).isoformat()
    for key, pdata in DEFAULT_PROFILES.items():
        cur.execute("SELECT 1 FROM institution_profiles WHERE profile_key = ?", (key,))
        if not cur.fetchone():
            cur.execute(
                "INSERT INTO institution_profiles (profile_key, data_json, updated_at) VALUES (?, ?, ?)",
                (key, json.dumps(pdata, ensure_ascii=False), now)
            )

    conn.commit()
    conn.close()


def get_profiles() -> Dict[str, Dict[str, Any]]:
    conn = get_conn()
    rows = conn.execute("SELECT profile_key, data_json, updated_at FROM institution_profiles").fetchall()
    conn.close()
    res = {}
    for r in rows:
        d = json.loads(r["data_json"])
        d["updated_at"] = r["updated_at"]
        res[r["profile_key"]] = d
    return res


def get_profile(key: str) -> Dict[str, Any]:
    conn = get_conn()
    row = conn.execute("SELECT data_json FROM institution_profiles WHERE profile_key = ?", (key,)).fetchone()
    conn.close()
    if row:
        return json.loads(row["data_json"])
    return DEFAULT_PROFILES.get(key, DEFAULT_PROFILES["akademik"]).copy()


def update_profile(key: str, data: Dict[str, Any]) -> Dict[str, Any]:
    current = get_profile(key)
    current.update({k: v for k, v in data.items() if v is not None})
    now = datetime.now(timezone.utc).isoformat()
    conn = get_conn()
    conn.execute(
        """INSERT INTO institution_profiles (profile_key, data_json, updated_at)
           VALUES (?, ?, ?)
           ON CONFLICT(profile_key) DO UPDATE SET data_json=excluded.data_json, updated_at=excluded.updated_at""",
        (key, json.dumps(current, ensure_ascii=False), now)
    )
    conn.commit()
    conn.close()
    return current


def next_serial_number(doc_type: str, org_code: str) -> str:
    meta = DOC_META.get(doc_type, {"code": "DOC"})
    year = datetime.now().strftime("%Y")
    clean_org = "".join(c for c in (org_code or "ORG").upper() if c.isalnum() or c == "-")[:10] or "ORG"
    counter_key = f"{clean_org}:{meta['code']}:{year}"

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("BEGIN IMMEDIATE")
    row = cur.execute("SELECT last_seq FROM serial_counters WHERE counter_key = ?", (counter_key,)).fetchone()
    seq = (row["last_seq"] if row else 0) + 1
    cur.execute(
        "INSERT INTO serial_counters (counter_key, last_seq) VALUES (?, ?) ON CONFLICT(counter_key) DO UPDATE SET last_seq=excluded.last_seq",
        (counter_key, seq)
    )
    conn.commit()
    conn.close()
    return f"{clean_org}/{meta['code']}/{year}/{seq:04d}"


def save_document(
    doc_id: str,
    serial_number: str,
    doc_type: str,
    category: str,
    title: str,
    recipient_name: str,
    recipient_id: str,
    issuer_name: str,
    payload: Dict[str, Any],
    profile: Dict[str, Any],
    payload_hash: str,
    pdf_filename: str,
    reissued_from: Optional[str] = None
) -> Dict[str, Any]:
    now = datetime.now(timezone.utc).isoformat()
    conn = get_conn()
    conn.execute("""
        INSERT INTO documents (
            id, serial_number, doc_type, category, title, recipient_name, recipient_id,
            issuer_name, payload_json, profile_json, payload_hash, pdf_filename,
            status, issued_at, reissued_from
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'VALID', ?, ?)
    """, (
        doc_id, serial_number, doc_type, category, title, recipient_name, recipient_id or "",
        issuer_name, json.dumps(payload, ensure_ascii=False), json.dumps(profile, ensure_ascii=False),
        payload_hash, pdf_filename, now, reissued_from
    ))
    conn.commit()
    conn.close()
    return {
        "id": doc_id,
        "serial_number": serial_number,
        "doc_type": doc_type,
        "category": category,
        "title": title,
        "recipient_name": recipient_name,
        "recipient_id": recipient_id,
        "issuer_name": issuer_name,
        "status": "VALID",
        "issued_at": now,
        "payload_hash": payload_hash,
    }


def list_documents(
    query: Optional[str] = None,
    category: Optional[str] = None,
    doc_type: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100
) -> List[Dict[str, Any]]:
    conn = get_conn()
    sql = "SELECT id, serial_number, doc_type, category, title, recipient_name, recipient_id, issuer_name, payload_hash, pdf_filename, status, revoked_reason, revoked_at, issued_at, reissued_from FROM documents WHERE 1=1"
    params: List[Any] = []
    if query:
        sql += " AND (serial_number LIKE ? OR recipient_name LIKE ? OR recipient_id LIKE ? OR title LIKE ?)"
        q = f"%{query}%"
        params.extend([q, q, q, q])
    if category:
        sql += " AND category = ?"
        params.append(category)
    if doc_type:
        sql += " AND doc_type = ?"
        params.append(doc_type)
    if status:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY issued_at DESC LIMIT ?"
    params.append(limit)
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_document_by_id(doc_id: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["payload"] = json.loads(d.pop("payload_json"))
    d["profile"] = json.loads(d.pop("profile_json"))
    return d


def get_document_by_serial(serial_number: str) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    row = conn.execute("SELECT * FROM documents WHERE serial_number = ?", (serial_number,)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["payload"] = json.loads(d.pop("payload_json"))
    d["profile"] = json.loads(d.pop("profile_json"))
    return d


def set_document_status(doc_id: str, new_status: str, reason: Optional[str] = None) -> bool:
    conn = get_conn()
    now = datetime.now(timezone.utc).isoformat()
    if new_status == "REVOKED":
        cur = conn.execute(
            "UPDATE documents SET status='REVOKED', revoked_reason=?, revoked_at=? WHERE id=?",
            (reason or "Dicabut oleh administrator", now, doc_id)
        )
    else:
        cur = conn.execute(
            "UPDATE documents SET status='VALID', revoked_reason=NULL, revoked_at=NULL WHERE id=?",
            (doc_id,)
        )
    conn.commit()
    changed = cur.rowcount > 0
    conn.close()
    return changed


def delete_document(doc_id: str) -> Optional[str]:
    conn = get_conn()
    row = conn.execute("SELECT pdf_filename FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if not row:
        conn.close()
        return None
    pdf_file = row["pdf_filename"]
    conn.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    conn.commit()
    conn.close()
    return pdf_file


def get_stats() -> Dict[str, Any]:
    conn = get_conn()
    total = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    valid = conn.execute("SELECT COUNT(*) FROM documents WHERE status='VALID'").fetchone()[0]
    revoked = conn.execute("SELECT COUNT(*) FROM documents WHERE status='REVOKED'").fetchone()[0]
    by_cat_rows = conn.execute("SELECT category, COUNT(*) c FROM documents GROUP BY category").fetchall()
    conn.close()
    by_cat = {r["category"]: r["c"] for r in by_cat_rows}
    return {
        "total": total,
        "valid": valid,
        "revoked": revoked,
        "akademik": by_cat.get("akademik", 0),
        "sertifikat": by_cat.get("sertifikat", 0),
        "bisnis": by_cat.get("bisnis", 0),
    }


init_db()
