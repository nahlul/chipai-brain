#!/usr/bin/env python3
"""
DocForge Desktop — jalankan generator dokumen sebagai aplikasi PC.

Mode pakai:
    python desktop.py                 # buka jendela aplikasi (pywebview), fallback ke browser
    python desktop.py --browser       # paksa buka di browser default
    python desktop.py --headless      # server saja (untuk uji / dipakai proses lain)
    python desktop.py --port 8765     # port tetap

Data (database, PDF, logo) disimpan di folder pengguna:
    Windows : %USERPROFILE%\\DocForge
    macOS   : ~/DocForge
    Linux   : ~/DocForge
Ubah lewat env DOCFORGE_HOME bila perlu.
"""

import os
import sys
import time
import socket
import argparse
import threading
import webbrowser
import subprocess
from pathlib import Path

APP_NAME = "DocForge"
VERSION = "1.0.0"


def app_home() -> Path:
    env = os.environ.get("DOCFORGE_HOME")
    home = Path(env) if env else Path.home() / "DocForge"
    for sub in ("data", "data/pdfs", "data/logos", "data/photos", "exports"):
        (home / sub).mkdir(parents=True, exist_ok=True)
    return home


def free_port(preferred: int = 0) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", preferred))
        return s.getsockname()[1]


def internal_dir() -> Path:
    """Folder resource saat dibundel PyInstaller."""
    base = getattr(sys, "_MEIPASS", None)
    return Path(base) if base else Path(__file__).resolve().parent


def prepare_env(home: Path, port: int) -> None:
    os.environ["DOCFORGE_DATA_DIR"] = str(home / "data")
    os.environ["DOCFORGE_TOKEN_FILE"] = str(home / "data" / ".admin_token")
    os.environ.setdefault("VERIFY_BASE", f"http://127.0.0.1:{port}")
    os.environ.setdefault("DOCFORGE_EXPORT_DIR", str(home / "exports"))
    # pastikan aplikasi web (app.py) bisa diimpor
    web_root = internal_dir()
    for candidate in (web_root, web_root / "docgen", web_root.parent / "docgen"):
        if candidate.is_dir() and str(candidate) not in sys.path:
            sys.path.insert(0, str(candidate))


def wait_ready(port: int, timeout: float = 40.0) -> bool:
    import urllib.request
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=1.5) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def run_server(port: int) -> None:
    import uvicorn
    uvicorn.run("app:app", host="127.0.0.1", port=port, log_level="warning", reload=False)


def open_folder(path: Path) -> None:
    try:
        if sys.platform.startswith("win"):
            os.startfile(str(path))  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
    except Exception as exc:
        print(f"[!] Tidak bisa membuka folder: {exc}")


def read_token(home: Path) -> str:
    tf = home / "data" / ".admin_token"
    for _ in range(80):
        if tf.exists():
            tok = tf.read_text(encoding="utf-8").strip()
            if tok:
                return tok
        time.sleep(0.15)
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description="DocForge Desktop")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--headless", action="store_true", help="jalankan server saja")
    ap.add_argument("--browser", action="store_true", help="buka di browser default")
    ap.add_argument("--no-window", action="store_true", help="sama seperti --headless")
    args = ap.parse_args()

    home = app_home()
    port = args.port or free_port()
    prepare_env(home, port)

    url = f"http://127.0.0.1:{port}"
    print(f"[*] {APP_NAME} {VERSION}")
    print(f"[*] Data    : {home}")
    print(f"[*] Server  : {url}")

    t = threading.Thread(target=run_server, args=(port,), daemon=True)
    t.start()

    if not wait_ready(port):
        print("[!] Server gagal start. Cek pesan error di atas.")
        return 1

    token = read_token(home)
    print(f"[*] Token   : {token}")
    print(f"[*] Folder PDF: {home / 'data' / 'pdfs'}")

    if args.headless or args.no_window:
        print("[*] Mode headless. Tekan Ctrl+C untuk berhenti.")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n[*] Berhenti.")
        return 0

    # 1) coba jendela native
    if not args.browser:
        try:
            import webview  # pywebview

            win = webview.create_window(
                f"{APP_NAME} — Generator Dokumen Resmi",
                url,
                width=1440,
                height=940,
                min_size=(1024, 700),
                text_select=True,
            )
            # tombol tambahan di jendela: buka folder PDF
            webview.start(debug=False)
            return 0
        except Exception as exc:
            print(f"[!] Jendela native tidak tersedia ({exc}). Membuka browser…")

    webbrowser.open(url)
    print("[*] Aplikasi dibuka di browser. Tutup jendela ini untuk mematikan server.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[*] Berhenti.")
    return 0


if __name__ == "__main__":
    sys.exit(main())