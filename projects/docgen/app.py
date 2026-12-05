"""
DocForge — Portal Generator Dokumen Resmi
FastAPI backend: dokumen akademik, sertifikat/ID card, dan dokumen bisnis.
Setiap dokumen mendapat nomor serial unik + QR verifikasi publik.
"""

import os
import sys
import io
import csv
import json
import uuid
import zipfile
import hashlib
import secrets
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, Request, HTTPException, Depends, Header, Query, UploadFile, File, Form, status
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse, StreamingResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

import db
import renderer
from db import DOC_META, DEFAULT_PROFILES

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
DATA_DIR = db.DATA_DIR

ADMIN_TOKEN = db.load_or_create_token()
VERIFY_BASE = os.environ.get("VERIFY_BASE", "https://docgen.chiphoster.com")
COOKIE_NAME = "docforge_session"

app = FastAPI(title="DocForge — Generator Dokumen Resmi", version="1.0.0")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"],
)

# ------------------------------------------------------------------ helpers

def _public_profile(profile: Dict[str, Any], logo: str) -> Dict[str, Any]:
    return {
        "name": profile.get("name", ""),
        "unit": profile.get("unit", ""),
        "code": profile.get("code", ""),
        "address": profile.get("address", ""),
        "contact": profile.get("contact", ""),
        "logo": logo,
    }


def verify_admin(
    request: Request,
    x_admin_token: Optional[str] = Header(None, alias="X-Admin-Token"),
) -> bool:
    token = x_admin_token or request.cookies.get(COOKIE_NAME)
    if not token or not secrets.compare_digest(token, ADMIN_TOKEN):
        raise HTTPException(status_code=401, detail="Sesi admin tidak valid. Silakan login kembali.")
    return True


def _norm_items(items: List[Dict[str, Any]], extra_discount_persen: float = 0.0, pajak_persen: float = 0.0):
    clean = []
    subtotal = 0.0
    for it in items or []:
        try:
            qty = float(it.get("qty") or 0)
        except (TypeError, ValueError):
            qty = 0
        try:
            harga = float(it.get("harga") or 0)
        except (TypeError, ValueError):
            harga = 0
        jumlah = round(qty * harga, 2)
        subtotal += jumlah
        clean.append({
            "deskripsi": str(it.get("deskripsi") or "").strip(),
            "qty": int(qty) if float(qty).is_integer() else qty,
            "harga": harga,
            "jumlah": jumlah,
        })
    diskon_nilai = round(subtotal * (extra_discount_persen / 100.0), 2) if extra_discount_persen else 0.0
    dasar = subtotal - diskon_nilai
    pajak_nilai = round(dasar * (pajak_persen / 100.0), 2) if pajak_persen else 0.0
    total = round(dasar + pajak_nilai, 2)
    return {
        "items": clean,
        "subtotal": subtotal,
        "diskon_persen": (int(extra_discount_persen) if float(extra_discount_persen).is_integer() else extra_discount_persen) if extra_discount_persen else "",
        "diskon_nilai": diskon_nilai,
        "pajak_persen": (int(pajak_persen) if float(pajak_persen).is_integer() else pajak_persen) if pajak_persen else "",
        "pajak_nilai": pajak_nilai,
        "total": total,
    }


def normalize_payload(doc_type: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    d = dict(raw or {})
    d["kota"] = (d.get("kota") or "").strip() or "Jakarta"

    if doc_type in ("invoice", "penawaran"):
        disc = float(d.get("diskon_persen") or 0)
        tax = float(d.get("pajak_persen") or 0)
        d.update(_norm_items(d.get("items") or [], disc, tax))
    elif doc_type == "transkrip":
        rows = []
        total_sks = 0
        total_mutu = 0.0
        for r in d.get("mata_kuliah") or []:
            try:
                sks = float(r.get("sks") or 0)
            except (TypeError, ValueError):
                sks = 0
            try:
                bobot = float(r.get("bobot") or 0)
            except (TypeError, ValueError):
                bobot = 0
            mutu = round(sks * bobot, 2)
            total_sks += sks
            total_mutu += mutu
            rows.append({
                "kode": str(r.get("kode") or ""),
                "nama": str(r.get("nama") or ""),
                "sks": int(sks) if float(sks).is_integer() else sks,
                "nilai": str(r.get("nilai") or "").upper(),
                "bobot": bobot,
                "mutu": mutu,
            })
        d["mata_kuliah"] = rows
        d["total_sks"] = int(total_sks) if float(total_sks).is_integer() else total_sks
        if not d.get("ipk"):
            d["ipk"] = round(total_mutu / total_sks, 2) if total_sks else "0.00"
    elif doc_type in ("kuitansi_akademik", "kuitansi_bisnis"):
        try:
            d["jumlah"] = float(d.get("jumlah") or 0)
        except (TypeError, ValueError):
            d["jumlah"] = 0.0
    return d


def payload_digest(payload: Dict[str, Any]) -> str:
    canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _make_pdf(doc_type: str, payload, profile, serial, digest, doc_id) -> str:
    html_str = renderer.render_html(doc_type, payload, profile, serial, digest, VERIFY_BASE, db.LOGOS_DIR)
    filename = f"{doc_id}.pdf"
    path = os.path.join(db.PDFS_DIR, filename)
    renderer.render_pdf(html_str, path)
    return filename


# ------------------------------------------------------------------ schemas

class LoginPayload(BaseModel):
    token: str = Field(..., min_length=4)


class GeneratePayload(BaseModel):
    doc_type: str
    data: Dict[str, Any]


class ProfilePayload(BaseModel):
    data: Dict[str, Any]


class StatusPayload(BaseModel):
    reason: Optional[str] = None


# ------------------------------------------------------------------ auth

@app.post("/api/admin/login")
def admin_login(payload: LoginPayload):
    if not secrets.compare_digest(payload.token.strip(), ADMIN_TOKEN):
        raise HTTPException(status_code=401, detail="Token admin salah.")
    resp = JSONResponse({"status": "success", "message": "Login berhasil"})
    resp.set_cookie(
        key=COOKIE_NAME, value=ADMIN_TOKEN, httponly=True, samesite="lax",
        secure=False, max_age=60 * 60 * 12, path="/",
    )
    return resp


@app.post("/api/admin/logout")
def admin_logout():
    resp = JSONResponse({"status": "success"})
    resp.delete_cookie(COOKIE_NAME, path="/")
    return resp


@app.get("/api/admin/me")
def admin_me(_: bool = Depends(verify_admin)):
    return {"status": "success", "authenticated": True}


# ------------------------------------------------------------------ meta

@app.get("/api/meta")
def get_meta():
    return {
        "doc_types": [{"key": k, **v} for k, v in DOC_META.items()],
        "categories": [
            {"key": "akademik", "label": "Dokumen Akademik"},
            {"key": "sertifikat", "label": "Sertifikat & ID Card"},
            {"key": "bisnis", "label": "Dokumen Bisnis"},
        ],
        "verify_base": VERIFY_BASE,
    }


@app.get("/api/profiles")
def get_profiles(_: bool = Depends(verify_admin)):
    profiles = db.get_profiles()
    for key, p in profiles.items():
        fn = p.get("logo_filename") or ""
        p["logo_url"] = f"/api/logo/{fn}" if fn else ""
    return {"status": "success", "profiles": profiles}


@app.put("/api/profiles/{key}")
def put_profile(key: str, payload: ProfilePayload, _: bool = Depends(verify_admin)):
    if key not in DEFAULT_PROFILES:
        raise HTTPException(status_code=404, detail="Profil institusi tidak dikenal.")
    updated = db.update_profile(key, payload.data)
    return {"status": "success", "profile": updated}


@app.post("/api/upload/logo/{key}")
async def upload_logo(key: str, file: UploadFile = File(...), _: bool = Depends(verify_admin)):
    if key not in DEFAULT_PROFILES:
        raise HTTPException(status_code=404, detail="Profil tidak dikenal.")
    ext = (os.path.splitext(file.filename or "")[1] or ".png").lower()
    if ext not in (".png", ".jpg", ".jpeg", ".svg", ".webp"):
        raise HTTPException(status_code=400, detail="Format logo harus PNG/JPG/SVG/WEBP.")
    content = await file.read()
    if len(content) > 4 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Ukuran logo maksimal 4MB.")
    filename = f"{key}-{uuid.uuid4().hex[:8]}{ext}"
    with open(os.path.join(db.LOGOS_DIR, filename), "wb") as f:
        f.write(content)
    db.update_profile(key, {"logo_filename": filename})
    return {"status": "success", "logo_url": f"/api/logo/{filename}"}


@app.get("/api/logo/{filename}")
def get_logo(filename: str):
    path = os.path.abspath(os.path.join(db.LOGOS_DIR, os.path.basename(filename)))
    if not path.startswith(os.path.abspath(db.LOGOS_DIR) + os.sep) or not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Logo tidak ditemukan.")
    return FileResponse(path)


@app.post("/api/upload/photo")
async def upload_photo(file: UploadFile = File(...), _: bool = Depends(verify_admin)):
    ext = (os.path.splitext(file.filename or "")[1] or ".jpg").lower()
    if ext not in (".png", ".jpg", ".jpeg", ".webp"):
        raise HTTPException(status_code=400, detail="Format foto harus PNG/JPG/WEBP.")
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Ukuran foto maksimal 5MB.")
    import base64
    mime = "jpeg" if ext in (".jpg", ".jpeg") else ext.lstrip(".")
    return {
        "status": "success",
        "data_uri": f"data:image/{mime};base64," + base64.b64encode(content).decode(),
    }


# ------------------------------------------------------------------ preview & generate

@app.post("/api/preview")
def preview_doc(payload: GeneratePayload, _: bool = Depends(verify_admin)):
    if payload.doc_type not in DOC_META:
        raise HTTPException(status_code=400, detail="Jenis dokumen tidak dikenal.")
    meta = DOC_META[payload.doc_type]
    profile = db.get_profile(meta["category"])
    data = normalize_payload(payload.doc_type, payload.data)
    dummy_serial = f"{profile.get('code','ORG')}/{meta['code']}/{datetime.now().strftime('%Y')}/PREVIEW"
    html_str = renderer.render_html(
        payload.doc_type, data, profile, dummy_serial,
        payload_digest(data), VERIFY_BASE, db.LOGOS_DIR, status="PREVIEW"
    )
    return {"status": "success", "html": html_str}


@app.post("/api/documents")
def create_document(payload: GeneratePayload, _: bool = Depends(verify_admin)):
    if payload.doc_type not in DOC_META:
        raise HTTPException(status_code=400, detail="Jenis dokumen tidak dikenal.")
    meta = DOC_META[payload.doc_type]
    profile = db.get_profile(meta["category"])
    data = normalize_payload(payload.doc_type, payload.data)

    nama = (data.get("nama") or data.get("klien") or data.get("diterima_dari") or data.get("kepada") or "").strip()
    if not nama:
        raise HTTPException(status_code=400, detail="Nama penerima dokumen wajib diisi.")
    ident = (data.get("nim") or data.get("id_number") or "").strip()

    serial = db.next_serial_number(payload.doc_type, profile.get("code", "ORG"))
    doc_id = uuid.uuid4().hex
    digest = payload_digest(data)

    pdf_name = _make_pdf(payload.doc_type, data, profile, serial, digest, doc_id)

    rec = db.save_document(
        doc_id=doc_id, serial_number=serial, doc_type=payload.doc_type, category=meta["category"],
        title=meta["label"], recipient_name=nama, recipient_id=ident,
        issuer_name=profile.get("name", ""), payload=data, profile=profile,
        payload_hash=digest, pdf_filename=pdf_name,
    )
    rec["verify_url"] = f"{VERIFY_BASE}/verify/{serial}"
    rec["download_url"] = f"/api/documents/{doc_id}/pdf"
    return {"status": "success", "document": rec}


@app.post("/api/documents/{doc_id}/reissue")
def reissue_document(doc_id: str, _: bool = Depends(verify_admin)):
    src = db.get_document_by_id(doc_id)
    if not src:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan.")
    meta = DOC_META.get(src["doc_type"])
    if not meta:
        raise HTTPException(status_code=400, detail="Jenis dokumen tidak dikenal.")
    profile = src["profile"]
    data = src["payload"]
    serial = db.next_serial_number(src["doc_type"], profile.get("code", "ORG"))
    new_id = uuid.uuid4().hex
    digest = payload_digest(data)
    pdf_name = _make_pdf(src["doc_type"], data, profile, serial, digest, new_id)
    rec = db.save_document(
        doc_id=new_id, serial_number=serial, doc_type=src["doc_type"], category=meta["category"],
        title=meta["label"], recipient_name=src["recipient_name"], recipient_id=src["recipient_id"] or "",
        issuer_name=src["issuer_name"], payload=data, profile=profile,
        payload_hash=digest, pdf_filename=pdf_name, reissued_from=doc_id,
    )
    rec["verify_url"] = f"{VERIFY_BASE}/verify/{serial}"
    rec["download_url"] = f"/api/documents/{new_id}/pdf"
    return {"status": "success", "document": rec}


# ------------------------------------------------------------------ bulk

@app.post("/api/bulk")
async def bulk_generate(
    doc_type: str = Form(...),
    csv_text: str = Form(""),
    file: Optional[UploadFile] = File(None),
    _: bool = Depends(verify_admin),
):
    if doc_type not in DOC_META:
        raise HTTPException(status_code=400, detail="Jenis dokumen tidak dikenal.")

    raw_csv = csv_text
    if file is not None:
        raw_csv = (await file.read()).decode("utf-8-sig", errors="replace")
    if not raw_csv.strip():
        raise HTTPException(status_code=400, detail="CSV kosong.")

    reader = csv.DictReader(io.StringIO(raw_csv))
    rows = [r for r in reader if any((v or "").strip() for v in r.values())]
    if not rows:
        raise HTTPException(status_code=400, detail="Tidak ada baris data pada CSV.")
    if len(rows) > 200:
        raise HTTPException(status_code=400, detail="Maksimal 200 baris per batch.")

    meta = DOC_META[doc_type]
    profile = db.get_profile(meta["category"])
    out = io.BytesIO()
    generated = []

    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for idx, row in enumerate(rows, start=1):
            data = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in row.items() if k}
            data = normalize_payload(doc_type, data)
            nama = (data.get("nama") or data.get("klien") or data.get("diterima_dari") or data.get("kepada") or f"Penerima {idx}").strip()
            serial = db.next_serial_number(doc_type, profile.get("code", "ORG"))
            doc_id = uuid.uuid4().hex
            digest = payload_digest(data)
            try:
                pdf_name = _make_pdf(doc_type, data, profile, serial, digest, doc_id)
            except Exception as exc:  # lewati baris bermasalah, lanjut
                generated.append({"row": idx, "error": str(exc)})
                continue
            db.save_document(
                doc_id=doc_id, serial_number=serial, doc_type=doc_type, category=meta["category"],
                title=meta["label"], recipient_name=nama,
                recipient_id=(data.get("nim") or data.get("id_number") or ""),
                issuer_name=profile.get("name", ""), payload=data, profile=profile,
                payload_hash=digest, pdf_filename=pdf_name,
            )
            safe_name = "".join(c for c in nama if c.isalnum() or c in (" ", "-", "_")).strip() or f"doc-{idx}"
            zf.write(os.path.join(db.PDFS_DIR, pdf_name), arcname=f"{idx:03d}-{safe_name}.pdf")
            generated.append({"row": idx, "serial": serial, "name": nama})

    out.seek(0)
    fname = f"batch-{doc_type}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.zip"
    headers = {
        "Content-Disposition": f'attachment; filename="{fname}"',
        "X-Generated-Count": str(len([g for g in generated if "serial" in g])),
    }
    return StreamingResponse(out, media_type="application/zip", headers=headers)


# ------------------------------------------------------------------ list / detail / pdf

@app.get("/api/documents")
def list_documents(
    q: Optional[str] = None, category: Optional[str] = None, doc_type: Optional[str] = None,
    status_f: Optional[str] = Query(None, alias="status"), limit: int = Query(100, ge=1, le=300),
    _: bool = Depends(verify_admin),
):
    rows = db.list_documents(query=q, category=category, doc_type=doc_type, status=status_f, limit=limit)
    for r in rows:
        r["verify_url"] = f"{VERIFY_BASE}/verify/{r['serial_number']}"
        r["download_url"] = f"/api/documents/{r['id']}/pdf"
    return {"status": "success", "total": len(rows), "documents": rows}


@app.get("/api/documents/{doc_id}")
def document_detail(doc_id: str, _: bool = Depends(verify_admin)):
    doc = db.get_document_by_id(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan.")
    doc["verify_url"] = f"{VERIFY_BASE}/verify/{doc['serial_number']}"
    doc["download_url"] = f"/api/documents/{doc_id}/pdf"
    doc["html"] = renderer.render_html(
        doc["doc_type"], doc["payload"], doc["profile"], doc["serial_number"],
        doc["payload_hash"], VERIFY_BASE, db.LOGOS_DIR, status=doc["status"]
    )
    return {"status": "success", "document": doc}


@app.get("/api/documents/{doc_id}/pdf")
def document_pdf(doc_id: str, request: Request, token: Optional[str] = Query(None),
                 x_admin_token: Optional[str] = Header(None, alias="X-Admin-Token")):
    # PDF boleh diunduh admin lewat sesi; atau siapa pun yang memegang serial (tautan verifikasi)
    supplied = x_admin_token or request.cookies.get(COOKIE_NAME) or token
    doc = db.get_document_by_id(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan.")
    is_admin = supplied and secrets.compare_digest(supplied, ADMIN_TOKEN)
    if not is_admin:
        key = token or ""
        if not (key and key == doc["payload_hash"][:24]):
            raise HTTPException(status_code=401, detail="Akses PDF ditolak.")
    path = os.path.join(db.PDFS_DIR, os.path.basename(doc["pdf_filename"] or ""))
    if not os.path.isfile(path):
        HTML = renderer.render_html(doc["doc_type"], doc["payload"], doc["profile"],
                                    doc["serial_number"], doc["payload_hash"], VERIFY_BASE,
                                    db.LOGOS_DIR, status=doc["status"])
        renderer.render_pdf(HTML, path)
    return FileResponse(path, media_type="application/pdf",
                        filename=f"{doc['serial_number'].replace('/', '-')}.pdf")


@app.post("/api/documents/{doc_id}/revoke")
def revoke_document(doc_id: str, payload: StatusPayload, _: bool = Depends(verify_admin)):
    if not db.set_document_status(doc_id, "REVOKED", payload.reason):
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan.")
    return {"status": "success", "message": "Dokumen dicabut."}


@app.post("/api/documents/{doc_id}/restore")
def restore_document(doc_id: str, _: bool = Depends(verify_admin)):
    if not db.set_document_status(doc_id, "VALID"):
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan.")
    return {"status": "success", "message": "Dokumen diaktifkan kembali."}


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str, _: bool = Depends(verify_admin)):
    pdf = db.delete_document(doc_id)
    if pdf is None:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan.")
    path = os.path.join(db.PDFS_DIR, os.path.basename(pdf))
    if os.path.isfile(path):
        try:
            os.remove(path)
        except OSError:
            pass
    return {"status": "success", "message": "Dokumen dan berkas PDF dihapus."}


@app.get("/api/stats")
def stats(_: bool = Depends(verify_admin)):
    return {"status": "success", **db.get_stats()}


# ------------------------------------------------------------------ verifikasi publik

@app.get("/api/verify/{serial:path}")
def api_verify(serial: str):
    doc = db.get_document_by_serial(serial)
    if not doc:
        return {"status": "not_found", "serial": serial}
    return {
        "status": "success",
        "valid": doc["status"] == "VALID",
        "serial_number": doc["serial_number"],
        "document_type": DOC_META.get(doc["doc_type"], {}).get("label", doc["doc_type"]),
        "category": doc["category"],
        "recipient_name": doc["recipient_name"],
        "recipient_id": doc["recipient_id"],
        "issuer": doc["issuer_name"],
        "issued_at": doc["issued_at"],
        "status_label": doc["status"],
        "revoked_reason": doc["revoked_reason"],
        "payload_hash": doc["payload_hash"],
    }


# ------------------------------------------------------------------ mode desktop

DESKTOP_EXPORT_DIR = os.environ.get("DOCFORGE_EXPORT_DIR", "")
DESKTOP_HOME = os.environ.get("DOCFORGE_HOME", "")


@app.get("/api/desktop/info")
def desktop_info():
    return {
        "desktop": bool(DESKTOP_EXPORT_DIR),
        "home": DESKTOP_HOME,
        "pdf_dir": db.PDFS_DIR,
        "export_dir": DESKTOP_EXPORT_DIR,
    }


@app.post("/api/documents/{doc_id}/save")
def save_document_to_folder(doc_id: str, _: bool = Depends(verify_admin)):
    """Mode desktop: salin PDF ke folder ekspor pengguna."""
    if not DESKTOP_EXPORT_DIR:
        raise HTTPException(status_code=400, detail="Fitur ini hanya tersedia di aplikasi desktop.")
    doc = db.get_document_by_id(doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Dokumen tidak ditemukan.")
    src = os.path.join(db.PDFS_DIR, os.path.basename(doc["pdf_filename"] or ""))
    if not os.path.isfile(src):
        raise HTTPException(status_code=404, detail="Berkas PDF belum dibuat.")
    os.makedirs(DESKTOP_EXPORT_DIR, exist_ok=True)
    safe_serial = doc["serial_number"].replace("/", "-")
    dest = os.path.join(DESKTOP_EXPORT_DIR, f"{safe_serial}.pdf")
    import shutil
    shutil.copy2(src, dest)
    return {"status": "success", "path": dest, "folder": DESKTOP_EXPORT_DIR}


@app.post("/api/desktop/open-folder")
def open_folder_endpoint(_: bool = Depends(verify_admin)):
    if not DESKTOP_EXPORT_DIR:
        raise HTTPException(status_code=400, detail="Hanya tersedia di aplikasi desktop.")
    try:
        import subprocess
        if os.name == "nt":
            os.startfile(DESKTOP_EXPORT_DIR)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", DESKTOP_EXPORT_DIR])
        else:
            subprocess.Popen(["xdg-open", DESKTOP_EXPORT_DIR])
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Gagal membuka folder: {exc}")
    return {"status": "success", "folder": DESKTOP_EXPORT_DIR}


@app.get("/verify", response_class=HTMLResponse)
def page_verify_home():
    path = os.path.join(STATIC_DIR, "verify.html")
    with open(path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read().replace("__SERIAL__", "", 1))


@app.get("/verify/{serial:path}", response_class=HTMLResponse)
def page_verify(serial: str):
    path = os.path.join(STATIC_DIR, "verify.html")
    with open(path, "r", encoding="utf-8") as f:
        return HTMLResponse(f.read().replace("__SERIAL__", serial, 1))


# ------------------------------------------------------------------ static pages

def _serve(name: str):
    path = os.path.join(STATIC_DIR, name)
    if os.path.isfile(path):
        with open(path, "r", encoding="utf-8") as f:
            return HTMLResponse(f.read())
    raise HTTPException(status_code=404, detail="Halaman tidak ditemukan.")


@app.get("/", response_class=HTMLResponse)
def home():
    return _serve("index.html")


@app.get("/app", response_class=HTMLResponse)
def app_page():
    return _serve("app.html")


@app.get("/admin", response_class=HTMLResponse)
def admin_page():
    return _serve("admin.html")


@app.get("/health")
def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=8090, reload=False)