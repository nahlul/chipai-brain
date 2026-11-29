#!/usr/bin/env python3
"""webcheck — audit website: availability, headers, TLS, aset rusak, eksposur, beban.

Stdlib only. Tidak butuh pip install apa pun.

Contoh:
    python3 webcheck.py http://104.64.215.247:3000
    python3 webcheck.py https://example.com --all --depth 2 --load 100
    python3 webcheck.py https://example.com --json hasil.json --quiet
"""

from __future__ import annotations

import argparse
import json
import re
import socket
import ssl
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Iterable

UA = "webcheck/1.0 (+audit; python-urllib)"

SEV_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4, "PASS": 5}

EXPOSURE_PATHS = [
    "/.env",
    "/.git/HEAD",
    "/.git/config",
    "/openapi.json",
    "/docs",
    "/redoc",
    "/server-status",
    "/config.json",
    "/package.json",
    "/docker-compose.yml",
    "/backup.zip",
    "/db.sql",
    "/.DS_Store",
    "/robots.txt",
    "/sitemap.xml",
    "/.well-known/security.txt",
    "/admin",
    "/api",
]

SECURITY_HEADERS = {
    "content-security-policy": ("MEDIUM", "Tidak ada CSP: XSS tidak dibatasi di browser"),
    "x-content-type-options": ("LOW", "Tidak ada X-Content-Type-Options: nosniff"),
    "x-frame-options": ("MEDIUM", "Tidak ada X-Frame-Options: rawan clickjacking"),
    "referrer-policy": ("LOW", "Tidak ada Referrer-Policy"),
    "permissions-policy": ("LOW", "Tidak ada Permissions-Policy"),
    "strict-transport-security": ("HIGH", "Tidak ada HSTS (wajib untuk HTTPS)"),
}


class LinkParser(HTMLParser):
    """Kumpulkan src/href untuk audit aset dan link."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.images: list[str] = []
        self.links: list[str] = []
        self.scripts: list[str] = []
        self.styles: list[str] = []
        self.forms: list[str] = []
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == "img":
            src = d.get("src") or d.get("data-src")
            if src:
                self.images.append(src)
        elif tag == "a" and d.get("href"):
            self.links.append(d["href"])
        elif tag == "script" and d.get("src"):
            self.scripts.append(d["src"])
        elif tag == "link" and d.get("href"):
            rel = (d.get("rel") or "").lower()
            if "stylesheet" in rel:
                self.styles.append(d["href"])
        elif tag == "form":
            self.forms.append(d.get("action") or "")
        elif tag == "title":
            self._in_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


@dataclass
class Finding:
    severity: str
    title: str
    detail: str
    evidence: str = ""

    def as_dict(self) -> dict:
        return {
            "severity": self.severity,
            "title": self.title,
            "detail": self.detail,
            "evidence": self.evidence,
        }


@dataclass
class Report:
    url: str
    findings: list[Finding] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def add(self, severity: str, title: str, detail: str, evidence: str = "") -> None:
        self.findings.append(Finding(severity, title, detail, evidence))

    def sorted_findings(self) -> list[Finding]:
        return sorted(self.findings, key=lambda f: SEV_ORDER.get(f.severity, 9))

    def count(self, severity: str) -> int:
        return sum(1 for f in self.findings if f.severity == severity)


def fetch(url: str, timeout: float, method: str = "GET", read_body: bool = True, max_bytes: int = 400_000):
    """Return (status, headers, body_bytes, elapsed, final_url, error)."""
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    ctx = ssl.create_default_context()
    start = time.perf_counter()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            body = resp.read(max_bytes) if read_body else b""
            elapsed = time.perf_counter() - start
            return resp.status, dict(resp.headers), body, elapsed, resp.geturl(), None
    except urllib.error.HTTPError as e:
        elapsed = time.perf_counter() - start
        try:
            body = e.read(max_bytes) if read_body else b""
        except Exception:
            body = b""
        return e.code, dict(e.headers or {}), body, elapsed, url, None
    except Exception as e:  # noqa: BLE001 - semua kegagalan jaringan jadi temuan
        elapsed = time.perf_counter() - start
        return None, {}, b"", elapsed, url, f"{type(e).__name__}: {e}"


def check_tls(host: str, port: int, timeout: float) -> tuple[dict, list[Finding]]:
    info: dict = {}
    findings: list[Finding] = []
    try:
        ctx = ssl.create_default_context()
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as ssock:
                cert = ssock.getpeercert()
                info["protocol"] = ssock.version()
                info["cipher"] = (ssock.cipher() or ("", "", 0))[0]
                if cert:
                    info["subject"] = dict(x[0] for x in cert.get("subject", ()))
                    info["issuer"] = dict(x[0] for x in cert.get("issuer", ()))
                    info["not_after"] = cert.get("notAfter")
                    exp = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(
                        tzinfo=timezone.utc
                    )
                    days = (exp - datetime.now(timezone.utc)).days
                    info["days_left"] = days
                    if days < 0:
                        findings.append(Finding("CRITICAL", "Sertifikat TLS kedaluwarsa", f"Lewat {-days} hari", cert["notAfter"]))
                    elif days < 14:
                        findings.append(Finding("HIGH", "Sertifikat TLS hampir kedaluwarsa", f"Sisa {days} hari", cert["notAfter"]))
    except ssl.SSLCertVerificationError as e:
        findings.append(Finding("HIGH", "Sertifikat TLS tidak valid", str(e)))
    except Exception as e:  # noqa: BLE001
        findings.append(Finding("INFO", "Pemeriksaan TLS dilewati", f"{type(e).__name__}: {e}"))
    return info, findings


def audit_headers(url: str, headers: dict, rep: Report) -> None:
    low = {k.lower(): v for k, v in headers.items()}
    is_https = url.lower().startswith("https://")

    disclosed = [k for k in ("server", "x-powered-by", "x-aspnet-version", "x-generator") if k in low]
    if disclosed:
        rep.add(
            "LOW",
            "Header membocorkan teknologi",
            "Membantu penyerang memilih exploit yang tepat",
            "; ".join(f"{k}: {low[k]}" for k in disclosed),
        )

    for header, (sev, msg) in SECURITY_HEADERS.items():
        if header == "strict-transport-security" and not is_https:
            continue
        if header not in low:
            rep.add(sev, f"Header hilang: {header}", msg, f"{header}: (tidak ada)")

    csp = low.get("content-security-policy", "")
    if csp and ("unsafe-inline" in csp or "unsafe-eval" in csp):
        rep.add("MEDIUM", "CSP lemah", "Memakai unsafe-inline/unsafe-eval sehingga XSS tetap jalan", csp[:200])

    acao = low.get("access-control-allow-origin", "")
    acac = low.get("access-control-allow-credentials", "")
    if acao == "*" and acac.lower() == "true":
        rep.add(
            "HIGH",
            "CORS berbahaya",
            "Wildcard origin + credentials: origin mana pun bisa membaca respons ber-kredensial",
            f"ACAO: {acao}; ACAC: {acac}",
        )
    elif acao == "*":
        rep.add("INFO", "CORS wildcard tanpa credentials", "Baca lintas origin tanpa cookie; risiko rendah", f"ACAO: {acao}")

    for cookie in headers.get("Set-Cookie", "").split(",") if headers.get("Set-Cookie") else []:
        c = cookie.strip()
        if not c:
            continue
        name = c.split("=")[0]
        missing = [f for f in ("HttpOnly", "Secure", "SameSite") if f.lower() not in c.lower()]
        if missing:
            sev = "MEDIUM" if "HttpOnly" in missing else "LOW"
            rep.add(sev, f"Cookie kurang atribut: {name}", "Flag keamanan cookie tidak lengkap", c[:160])


def audit_page(url: str, body: bytes, timeout: float, rep: Report, depth_hits: dict) -> None:
    try:
        html = body.decode("utf-8", errors="replace")
    except Exception:
        return
    p = LinkParser()
    try:
        p.feed(html)
    except Exception:
        pass

    rep.meta.setdefault("pages", {})[url] = {
        "title": p.title.strip()[:120],
        "images": len(p.images),
        "links": len(p.links),
        "scripts": len(p.scripts),
        "forms": len(p.forms),
    }

    base = url
    assets: list[tuple[str, str]] = []
    for src in p.images:
        assets.append(("img", urllib.parse.urljoin(base, src)))
    for src in p.scripts + p.styles:
        assets.append(("asset", urllib.parse.urljoin(base, src)))

    if url.lower().startswith("https://"):
        for kind, u in assets:
            if u.lower().startswith("http://"):
                rep.add("HIGH", "Mixed content", "Aset HTTP di halaman HTTPS diblokir browser", u)

    uniq = list({u for _, u in assets})
    broken: list[str] = []
    if uniq:
        with ThreadPoolExecutor(max_workers=12) as ex:
            futs = {ex.submit(fetch, u, timeout, "GET", False): u for u in uniq}
            for fut in as_completed(futs):
                u = futs[fut]
                status, _, _, _, _, err = fut.result()
                if err or status is None or status >= 400:
                    broken.append(f"{u} -> {status if status else err}")
    if broken:
        rep.add(
            "HIGH",
            f"Aset rusak di {url}",
            f"{len(broken)} dari {len(uniq)} gambar/script/CSS gagal dimuat. Ini yang bikin foto tampil broken.",
            "\n".join(broken[:15]),
        )
    else:
        rep.add("PASS", f"Aset lengkap di {url}", f"{len(uniq)} aset gambar/script/CSS termuat semua")

    hosts = urllib.parse.urlparse(url).netloc
    internal = []
    for href in p.links:
        if href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        u = urllib.parse.urljoin(base, href)
        if urllib.parse.urlparse(u).netloc == hosts and u not in depth_hits:
            internal.append(u.split("#")[0])
    rep.meta.setdefault("internal_links", [])
    rep.meta["internal_links"].extend(sorted(set(internal))[:200])


def audit_exposure(base: str, timeout: float, rep: Report) -> None:
    root = f"{urllib.parse.urlparse(base).scheme}://{urllib.parse.urlparse(base).netloc}"
    hits: list[str] = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch, root + p, timeout, "GET", True, 20_000): p for p in EXPOSURE_PATHS}
        for fut in as_completed(futs):
            path = futs[fut]
            status, headers, body, _, final, err = fut.result()
            if err or status is None:
                continue
            text = body.decode("utf-8", errors="replace")
            interesting = False
            note = ""
            if path == "/.env" and status == 200 and "=" in text:
                interesting, note = True, "File .env terbaca publik"
            elif path.startswith("/.git") and status == 200:
                interesting, note = True, "Metadata git terekspos"
            elif path == "/openapi.json" and status == 200 and '"paths"' in text:
                interesting, note = True, "Skema API terbuka publik"
            elif path in ("/docs", "/redoc") and status == 200:
                interesting, note = True, "Dokumentasi API interaktif terbuka"
            elif path == "/server-status" and status == 200 and "Server Status" in text:
                interesting, note = True, "Status server Apache terekspos"
            elif path in ("/db.sql", "/backup.zip", "/.DS_Store") and status == 200 and len(body) > 100:
                interesting, note = True, "File cadangan terekspos"
            elif path == "/docker-compose.yml" and status == 200 and "services:" in text:
                interesting, note = True, "Konfigurasi docker terekspos"
            elif path == "/admin" and status == 200:
                interesting, note = True, "Panel admin dapat diakses"
            if interesting:
                sev = "HIGH" if path.startswith("/.git") or path == "/.env" or path.endswith(".sql") else "MEDIUM"
                rep.add(sev, f"Eksposur: {path}", note, f"{status} {len(body)}B")
                hits.append(f"{path} ({status})")

    robots_status, _, robots_body, _, _, _ = fetch(root + "/robots.txt", timeout, "GET", True, 20_000)
    if robots_status == 200:
        rep.add("INFO", "robots.txt ada", "Isinya bisa membocorkan path internal", robots_body.decode("utf-8", "replace")[:200])
    dir_status, dir_headers, dir_body, _, _, _ = fetch(root + "/", timeout, "GET", True, 20_000)
    if dir_status == 200 and "index of /" in dir_body.decode("utf-8", "replace").lower():
        rep.add("HIGH", "Directory listing aktif", "Isi folder terlihat publik", root + "/")


def audit_redirects(url: str, timeout: float, rep: Report) -> str:
    chain = [url]
    cur = url
    for _ in range(8):
        status, headers, _, _, final, err = fetch(cur, timeout, "GET", False)
        if err or status is None:
            rep.add("CRITICAL", "Host tidak dapat dihubungi", err or "tanpa respons", cur)
            return cur
        if final and final != cur:
            chain.append(final)
            cur = final
            continue
        low = {k.lower(): v for k, v in headers.items()}
        loc = low.get("location")
        if status in (301, 302, 303, 307, 308) and loc:
            nxt = urllib.parse.urljoin(cur, loc)
            chain.append(nxt)
            cur = nxt
            continue
        break
    rep.meta["redirect_chain"] = chain
    if len(chain) > 1:
        rep.add("INFO", "Rantai redirect", f"{len(chain)} lompatan", " -> ".join(chain))
    if url.lower().startswith("http://"):
        final_url = chain[-1]
        if final_url.lower().startswith("http://"):
            rep.add("MEDIUM", "Tidak ada HTTPS", "Traffic berjalan tanpa enkripsi; cookie dan password bisa disadap", url)
    return chain[-1]


def audit_load(url: str, count: int, workers: int, timeout: float, rep: Report) -> None:
    times: list[float] = []
    errors = 0
    status_counts: dict[int, int] = {}

    def one(_i: int):
        status, _, _, elapsed, _, err = fetch(url, timeout, "GET", False)
        return status, elapsed, err

    start = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for fut in as_completed([ex.submit(one, i) for i in range(count)]):
            status, elapsed, err = fut.result()
            times.append(elapsed)
            if err or status is None:
                errors += 1
            else:
                status_counts[status] = status_counts.get(status, 0) + 1
    total = time.perf_counter() - start

    if not times:
        rep.add("HIGH", "Load test gagal total", "Tidak ada respons", "")
        return
    times_sorted = sorted(times)
    p95 = times_sorted[max(0, int(len(times_sorted) * 0.95) - 1)]
    stats = {
        "requests": count,
        "concurrency": workers,
        "errors": errors,
        "duration_s": round(total, 2),
        "rps": round(count / total, 1) if total else 0,
        "min_ms": round(min(times) * 1000, 1),
        "avg_ms": round(statistics.mean(times) * 1000, 1),
        "p95_ms": round(p95 * 1000, 1),
        "max_ms": round(max(times) * 1000, 1),
        "status": status_counts,
    }
    rep.meta["load"] = stats

    if errors:
        rep.add("HIGH", "Error saat beban", f"{errors}/{count} request gagal", json.dumps(status_counts))
    if stats["p95_ms"] > 2000:
        rep.add("MEDIUM", "Respons lambat saat beban", f"p95 {stats['p95_ms']} ms", json.dumps(stats))
    elif stats["p95_ms"] > 800:
        rep.add("LOW", "Respons agak lambat", f"p95 {stats['p95_ms']} ms", json.dumps(stats))
    else:
        rep.add("PASS", "Performa beban sehat", f"p95 {stats['p95_ms']} ms, {stats['rps']} rps")


def crawl(start: str, depth: int, timeout: float, rep: Report) -> None:
    seen: set[str] = set()
    frontier = [start]
    for level in range(depth + 1):
        next_frontier: list[str] = []
        for u in frontier[:12]:
            if u in seen:
                continue
            seen.add(u)
            status, _, body, _, _, err = fetch(u, timeout, "GET", True)
            if err or status is None or status >= 400 or not body:
                continue
            audit_page(u, body, timeout, rep, rep.meta.setdefault("_seen", {}))
            if level < depth:
                for link in rep.meta.get("internal_links", []):
                    if link not in seen and link not in next_frontier:
                        next_frontier.append(link)
        frontier = next_frontier[:12]
        if not frontier:
            break


def print_report(rep: Report, quiet: bool) -> None:
    print()
    print("=" * 74)
    print(f" WEBCHECK — {rep.url}")
    print(f" {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 74)

    if not quiet:
        base = rep.meta.get("base", {})
        if base:
            print(f" Status awal : {base.get('status')}")
            print(f" Respons     : {base.get('elapsed_ms')} ms")
            print(f" Ukuran body : {base.get('bytes')} B")
            print(f" Server      : {base.get('server') or '-'}")
        if rep.meta.get("tls"):
            t = rep.meta["tls"]
            print(f" TLS         : {t.get('protocol')} / {t.get('cipher')}")
            if t.get("days_left") is not None:
                print(f" Sertifikat  : sisa {t['days_left']} hari ({t.get('not_after')})")
        totals = {k: rep.count(k) for k in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO", "PASS")}
        print(f" Temuan      : " + ", ".join(f"{k}={v}" for k, v in totals.items() if v))
        print()

    icon = {
        "CRITICAL": "[CRIT]",
        "HIGH": "[HIGH]",
        "MEDIUM": "[MED] ",
        "LOW": "[LOW] ",
        "INFO": "[INFO]",
        "PASS": "[ OK ]",
    }
    for f in rep.sorted_findings():
        if quiet and f.severity in ("PASS", "INFO"):
            continue
        print(f"{icon.get(f.severity, '[----]')} {f.title}")
        if f.detail:
            print(f"        {f.detail}")
        if f.evidence:
            for line in str(f.evidence).splitlines()[:8]:
                print(f"        > {line[:150]}")
    print()
    print("=" * 74)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Audit website: status, header, TLS, aset rusak, eksposur, beban.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Contoh:\n  python3 webcheck.py http://104.64.215.247:3000\n  python3 webcheck.py https://contoh.com --all --depth 2 --load 100",
    )
    ap.add_argument("url", help="URL target, mis. http://host:3000")
    ap.add_argument("--timeout", type=float, default=10.0, help="Timeout per request (detik)")
    ap.add_argument("--depth", type=int, default=0, help="Kedalaman crawl internal link (0 = hanya halaman awal)")
    ap.add_argument("--load", type=int, default=0, help="Jumlah request untuk load test (0 = lewati)")
    ap.add_argument("--workers", type=int, default=20, help="Konkurensi load test")
    ap.add_argument("--all", action="store_true", help="Jalankan semua: crawl depth 1, eksposur, load 50")
    ap.add_argument("--exposure", action="store_true", help="Cek path sensitif yang terekspos")
    ap.add_argument("--json", metavar="FILE", help="Simpan laporan JSON ke file")
    ap.add_argument("--quiet", action="store_true", help="Sembunyikan temuan PASS/INFO")
    args = ap.parse_args(argv)

    url = args.url if "://" in args.url else "http://" + args.url
    if args.all:
        args.depth = max(args.depth, 1)
        args.exposure = True
        args.load = args.load or 50

    rep = Report(url=url)
    print(f"[*] Memeriksa {url} ...", file=sys.stderr)

    status, headers, body, elapsed, final_url, err = fetch(url, args.timeout, "GET", True)
    rep.meta["base"] = {
        "status": status,
        "elapsed_ms": round(elapsed * 1000, 1),
        "bytes": len(body),
        "server": headers.get("Server"),
    }
    if err or status is None:
        rep.add("CRITICAL", "Website tidak dapat diakses", err or "tanpa respons", url)
        print_report(rep, args.quiet)
        return 2

    if status >= 500:
        rep.add("CRITICAL", f"Server error {status}", "Situs mengembalikan error server", url)
    elif status >= 400:
        rep.add("HIGH", f"Klien error {status}", "Halaman tidak tersedia", url)
    else:
        rep.add("PASS", f"Halaman merespons {status}", f"{round(elapsed*1000,1)} ms, {len(body)} byte")

    host = urllib.parse.urlparse(url).hostname or ""
    port = urllib.parse.urlparse(url).port or (443 if url.startswith("https") else 80)
    if url.lower().startswith("https://"):
        tls_info, tls_findings = check_tls(host, port, args.timeout)
        rep.meta["tls"] = tls_info
        rep.findings.extend(tls_findings)

    audit_headers(url, headers, rep)
    final = audit_redirects(url, args.timeout, rep)
    audit_page(final, body, args.timeout, rep, rep.meta.setdefault("_seen", {}))

    if args.depth:
        crawl(final, args.depth, args.timeout, rep)
    if args.exposure:
        print("[*] Mengecek eksposur path ...", file=sys.stderr)
        audit_exposure(final, args.timeout, rep)
    if args.load:
        print(f"[*] Load test {args.load} request ...", file=sys.stderr)
        audit_load(final, args.load, args.workers, args.timeout, rep)

    rep.meta.pop("_seen", None)
    rep.meta.pop("internal_links", None)

    print_report(rep, args.quiet)

    if args.json:
        payload = {
            "url": url,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "meta": rep.meta,
            "score": {
                "critical": rep.count("CRITICAL"),
                "high": rep.count("HIGH"),
                "medium": rep.count("MEDIUM"),
                "low": rep.count("LOW"),
                "info": rep.count("INFO"),
                "pass": rep.count("PASS"),
            },
            "findings": [f.as_dict() for f in rep.sorted_findings()],
        }
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
        print(f"[+] Laporan JSON: {args.json}", file=sys.stderr)

    return 1 if rep.count("CRITICAL") or rep.count("HIGH") else 0


if __name__ == "__main__":
    raise SystemExit(main())