"""E2E test API DocForge: generate 8 dokumen, PDF, verifikasi, revoke, bulk."""
import json, os, sys, urllib.request, urllib.error, http.cookiejar, io, zipfile

BASE = "http://127.0.0.1:8090"
TOKEN = open("/root/chipai-brain/projects/docgen/data/.admin_token").read().strip()
CJ = http.cookiejar.CookieJar()
OP = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CJ))


def call(path, method="GET", body=None, raw=False):
    data = None
    headers = {"User-Agent": "DocForgeTest/1.0"}
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with OP.open(req, timeout=60) as r:
            content = r.read()
            return r.status, (content if raw else json.loads(content.decode())), dict(r.headers)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode()), dict(e.headers)
        except Exception:
            return e.code, {"detail": "non-json"}, dict(e.headers)


SAMPLES = {
    "skak": {"nama": "Ahmad Rizky Pratama", "nim": "202201340018", "program_studi": "Sistem Informasi",
             "fakultas": "Sains & Teknologi", "semester": "Semester 6 (Enam)",
             "tahun_akademik": "2025/2026", "keperluan": "pengajuan beasiswa", "kota": "Palembang"},
    "transkrip": {"nama": "Ahmad Rizky Pratama", "nim": "202201340018", "program_studi": "Sistem Informasi",
                  "fakultas": "Sains & Teknologi", "angkatan": "2022", "kota": "Palembang",
                  "mata_kuliah": [{"kode": "SI101", "nama": "Algoritma", "sks": 3, "nilai": "A", "bobot": 4},
                                  {"kode": "SI102", "nama": "Basis Data", "sks": 3, "nilai": "A", "bobot": 4}]},
    "kuitansi_akademik": {"diterima_dari": "Ahmad Rizky Pratama", "jumlah": 4500000, "kota": "Palembang",
                          "untuk": "UKT Semester Genap 2025/2026", "metode": "Transfer Bank",
                          "no_referensi": "VA-1122"},
    "sertifikat": {"nama": "Ahmad Rizky Pratama", "peran": "Peserta", "jenis": "Sertifikat Kelulusan",
                   "kegiatan": "Pelatihan Cloud Infrastructure", "tanggal_mulai": "2026-11-10",
                   "tanggal_selesai": "2026-11-14", "lokasi": "Jakarta", "durasi": 40, "kota": "Jakarta"},
    "idcard": {"nama": "Ahmad Rizky Pratama", "peran": "Cloud Engineer", "id_number": "EMP-2026-0041",
               "unit": "Infrastruktur", "berlaku_hingga": "2027-12-31"},
    "invoice": {"klien": "PT Nusantara Retail", "alamat_klien": "Jl. Sudirman 52, Jakarta",
                "jatuh_tempo": "2026-12-15", "diskon_persen": 0, "pajak_persen": 11, "kota": "Jakarta",
                "items": [{"deskripsi": "Implementasi VPS", "qty": 1, "harga": 4500000},
                          {"deskripsi": "Optimasi DB", "qty": 2, "harga": 1250000}]},
    "kuitansi_bisnis": {"diterima_dari": "PT Nusantara Retail", "jumlah": 11377500, "kota": "Jakarta",
                        "untuk": "Pelunasan implementasi infrastruktur", "metode": "Transfer BCA",
                        "no_referensi": "TRX-8891"},
    "penawaran": {"kepada": "PT Nusantara Retail", "alamat": "Jl. Sudirman 52, Jakarta",
                  "perihal": "pengembangan aplikasi", "pajak_persen": 11,
                  "berlaku_hingga": "2026-12-20", "kota": "Jakarta",
                  "syarat": "DP 50%.\nGaransi 3 bulan.",
                  "items": [{"deskripsi": "Desain arsitektur", "qty": 1, "harga": 5500000},
                            {"deskripsi": "Pengembangan", "qty": 1, "harga": 15000000}]},
}


def main():
    print("=" * 68)
    st, body, _ = call("/api/admin/login", "POST", {"token": TOKEN})
    print(f"[login] {st} {body.get('message','')}")
    assert st == 200

    ok = fail = 0
    created = []
    print("\n--- GENERATE 8 DOKUMEN ---")
    for dt, data in SAMPLES.items():
        st, body, _ = call("/api/documents", "POST", {"doc_type": dt, "data": data})
        if st == 200 and body.get("status") == "success":
            d = body["document"]
            created.append(d)
            print(f"  OK   {dt:20s} {d['serial_number']:26s} id={d['id'][:8]}")
            ok += 1
        else:
            print(f"  FAIL {dt:20s} {st} {body}")
            fail += 1

    print("\n--- PDF DOWNLOAD ---")
    for d in created:
        st, raw, hdrs = call(d["download_url"], raw=True)
        size = len(raw) if isinstance(raw, bytes) else 0
        magic = raw[:4] if isinstance(raw, bytes) else b""
        good = st == 200 and magic == b"%PDF"
        print(f"  {'OK  ' if good else 'FAIL'} {d['doc_type']:20s} {size/1024:6.1f} KB  magic={magic}")
        if not good:
            fail += 1

    print("\n--- VERIFIKASI PUBLIK ---")
    # serial punya slash -> route :path
    for d in created[:3]:
        st, body, _ = call("/api/verify/" + d["serial_number"])
        valid = body.get("valid") is True and body.get("status") == "success"
        print(f"  {'OK  ' if valid else 'FAIL'} {d['serial_number']:26s} valid={body.get('valid')}")
        if not valid:
            fail += 1

    print("\n--- REVOKE + CEK STATUS ---")
    target = created[0]
    st, body, _ = call(f"/api/documents/{target['id']}/revoke", "POST", {"reason": "uji pencabutan"})
    print(f"  revoke: {st} {body.get('message','')}")
    st, body, _ = call("/api/verify/" + target["serial_number"])
    print(f"  status sekarang: valid={body.get('valid')} label={body.get('status_label')} alasan={body.get('revoked_reason')}")
    if body.get("valid") is not False:
        fail += 1
    st, body, _ = call(f"/api/documents/{target['id']}/restore", "POST")
    print(f"  restore: {st} {body.get('message','')}")

    print("\n--- REISSUE ---")
    st, body, _ = call(f"/api/documents/{target['id']}/reissue", "POST")
    if st == 200:
        print(f"  OK serial baru: {body['document']['serial_number']}")
        created.append(body["document"])
    else:
        print(f"  FAIL {st} {body}")
        fail += 1

    print("\n--- BULK CSV ---")
    csv_text = "nama,nim,program_studi,fakultas,semester,tahun_akademik,keperluan,kota\n"
    for i in range(1, 4):
        csv_text += f"Peserta Bulk {i},202201{i:03d},Sistem Informasi,Sains & Teknologi,Semester 4,2025/2026,uji massal,Palembang\n"

    boundary = "----DocForgeBoundary"
    parts = []
    for name, val in [("doc_type", "skak"), ("csv_text", csv_text)]:
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{val}\r\n")
    parts.append(f"--{boundary}--\r\n")
    payload = "".join(parts).encode()

    req = urllib.request.Request(BASE + "/api/bulk", data=payload, method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    try:
        with OP.open(req, timeout=120) as r:
            content = r.read()
            cnt = r.headers.get("X-Generated-Count")
            zf = zipfile.ZipFile(io.BytesIO(content))
            names = zf.namelist()
            print(f"  OK   ZIP {len(content)/1024:.1f} KB, {len(names)} PDF, header-count={cnt}")
            print(f"       contoh: {names[:2]}")
            ok += 1
    except Exception as e:
        print(f"  FAIL bulk: {e}")
        fail += 1

    print("\n--- STATS & LIST ---")
    st, body, _ = call("/api/stats")
    print(f"  stats: {body}")
    st, body, _ = call("/api/documents?limit=5")
    print(f"  list: total={body.get('total')} terbaru={body['documents'][0]['serial_number'] if body.get('documents') else '-'}")

    print("\n--- AKSES TANPA AUTH ---")
    req = urllib.request.Request(BASE + "/api/documents")
    try:
        urllib.request.urlopen(req, timeout=10)
        print("  FAIL: endpoint terbuka tanpa auth!")
        fail += 1
    except urllib.error.HTTPError as e:
        print(f"  OK   /api/documents tanpa sesi -> {e.code}")

    print("\n" + "=" * 68)
    print(f"HASIL: {ok} sukses, {fail} gagal")


if __name__ == "__main__":
    main()