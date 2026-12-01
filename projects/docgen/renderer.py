"""
Renderer dokumen: HTML (untuk preview) + PDF (via WeasyPrint).
Setiap dokumen membawa nomor serial unik dan QR code menuju halaman verifikasi.
"""

import io
import base64
import html
from datetime import datetime
from typing import Dict, Any, List
from jinja2 import Environment, BaseLoader
import segno

from db import DOC_META

# ---------------------------------------------------------------- helpers

SATUAN = ["", "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan", "sepuluh", "sebelas"]


def _terbilang_int(n: int) -> str:
    if n < 12:
        return SATUAN[n]
    if n < 20:
        return _terbilang_int(n - 10) + " belas"
    if n < 100:
        return _terbilang_int(n // 10) + " puluh " + _terbilang_int(n % 10)
    if n < 200:
        return "seratus " + _terbilang_int(n - 100)
    if n < 1000:
        return _terbilang_int(n // 100) + " ratus " + _terbilang_int(n % 100)
    if n < 2000:
        return "seribu " + _terbilang_int(n - 1000)
    if n < 1000000:
        return _terbilang_int(n // 1000) + " ribu " + _terbilang_int(n % 1000)
    if n < 1000000000:
        return _terbilang_int(n // 1000000) + " juta " + _terbilang_int(n % 1000000)
    if n < 1000000000000:
        return _terbilang_int(n // 1000000000) + " miliar " + _terbilang_int(n % 1000000000)
    return _terbilang_int(n // 1000000000000) + " triliun " + _terbilang_int(n % 1000000000000)


def terbilang(amount) -> str:
    try:
        val = float(amount)
    except (TypeError, ValueError):
        return ""
    rupiah = int(val)
    sen = int(round((val - rupiah) * 100))
    words = _terbilang_int(rupiah).strip()
    words = " ".join(w for w in words.split() if w)
    out = (words or "nol") + " rupiah"
    if sen:
        out += f" {_terbilang_int(sen)} sen"
    return out.capitalize()


def rupiah(amount) -> str:
    try:
        val = float(amount or 0)
    except (TypeError, ValueError):
        return "Rp 0"
    s = f"{val:,.0f}".replace(",", ".")
    return f"Rp {s}"


def qr_data_uri(text: str, scale: int = 6) -> str:
    buf = io.BytesIO()
    segno.make(text, error="m").save(buf, kind="png", scale=scale, border=1)
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"


def logo_uri(profile: Dict[str, Any], logos_dir: str) -> str:
    import os
    fn = (profile or {}).get("logo_filename") or ""
    if fn:
        path = os.path.join(logos_dir, os.path.basename(fn))
        if os.path.isfile(path):
            ext = os.path.splitext(path)[1].lower().lstrip(".") or "png"
            mime = "jpeg" if ext in ("jpg", "jpeg") else ext
            with open(path, "rb") as f:
                return f"data:image/{mime};base64,{base64.b64encode(f.read()).decode()}"
    return ""


def fmt_date(value: str, long_format: bool = True) -> str:
    if not value:
        return "-"
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S"):
        try:
            dt = datetime.strptime(value[:len("2026-11-30T12:00:00")], "%Y-%m-%dT%H:%M:%S")
            break
        except ValueError:
            dt = None
    if dt is None:
        try:
            dt = datetime.strptime(value[:10], "%Y-%m-%d")
        except ValueError:
            return value
    bulan = ["Januari", "Februari", "Maret", "April", "Mei", "Juni",
             "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    if long_format:
        return f"{dt.day} {bulan[dt.month - 1]} {dt.year}"
    return f"{dt.day:02d}/{dt.month:02d}/{dt.year}"


def date_range(start: str, end: str) -> str:
    """Rentang tanggal ringkas: 10-14 November 2026 / 28 Nov - 3 Des 2026."""
    bulan = ["Januari", "Februari", "Maret", "April", "Mei", "Juni",
             "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    try:
        a = datetime.strptime(start[:10], "%Y-%m-%d")
        b = datetime.strptime(end[:10], "%Y-%m-%d")
    except (ValueError, TypeError):
        return fmt_date(start) + " \u2013 " + fmt_date(end)
    if a == b:
        return fmt_date(start)
    if a.year == b.year and a.month == b.month:
        return f"{a.day}\u2013{b.day} {bulan[b.month-1]} {b.year}"
    if a.year == b.year:
        return f"{a.day} {bulan[a.month-1]} \u2013 {b.day} {bulan[b.month-1]} {b.year}"
    return f"{fmt_date(start)} \u2013 {fmt_date(end)}"


def today_long() -> str:
    return fmt_date(datetime.now().strftime("%Y-%m-%d"))


# ---------------------------------------------------------------- CSS

SHARED_CSS = """
@page { size: A4; margin: 17mm 16mm 14mm 16mm; }
* { box-sizing: border-box; }
body { font-family: "Liberation Serif", "DejaVu Serif", serif; color: #10161f; font-size: 11pt; line-height: 1.55; margin: 0; }
.kop { width: 100%; border-bottom: 2.5pt solid #14315c; padding-bottom: 8pt; margin-bottom: 14pt; }
.kop td { vertical-align: middle; }
.kop-logo { width: 62pt; }
.kop-logo img { width: 58pt; height: 58pt; object-fit: contain; }
.kop-logo .ph { width: 56pt; height: 56pt; border: 1pt solid #14315c; border-radius: 4pt;
  text-align: center; font-family: "DejaVu Sans", sans-serif; font-size: 7pt; color: #14315c; padding-top: 20pt; }
.kop-text { text-align: center; }
.kop-text .org { font-family: "Liberation Serif", serif; font-size: 17pt; font-weight: bold; letter-spacing: .6pt; color: #14315c; }
.kop-text .unit { font-family: "DejaVu Sans", sans-serif; font-size: 8.5pt; letter-spacing: 1.4pt; text-transform: uppercase; color: #33475f; margin-top: 2pt; }
.kop-text .addr { font-family: "DejaVu Sans", sans-serif; font-size: 7.2pt; color: #55677d; margin-top: 3pt; }
.doc-title { text-align: center; font-size: 13.5pt; font-weight: bold; letter-spacing: 1.6pt; text-transform: uppercase;
  text-decoration: underline; text-underline-offset: 5pt; margin: 4pt 0 2pt; }
.doc-number { text-align: center; font-family: "DejaVu Sans", sans-serif; font-size: 8.5pt; color: #33475f; margin-bottom: 16pt; }
p { margin: 0 0 8pt; text-align: justify; }
table.data { width: 100%; border-collapse: collapse; font-size: 10pt; margin: 6pt 0 12pt; }
table.data th { background: #eef2f7; border: .7pt solid #b8c4d4; padding: 5pt 7pt; text-align: left;
  font-family: "DejaVu Sans", sans-serif; font-size: 8.3pt; letter-spacing: .4pt; text-transform: uppercase; color: #14315c; }
table.data td { border: .7pt solid #cdd6e2; padding: 5pt 7pt; vertical-align: top; }
table.data tr:nth-child(even) td { background: #f8fafc; }
table.meta { border-collapse: collapse; font-size: 10.5pt; margin: 0 0 12pt; }
table.meta td { padding: 2.6pt 0; vertical-align: top; }
table.meta td.k { width: 130pt; color: #55677d; font-family: "DejaVu Sans", sans-serif; font-size: 8.6pt; padding-top: 4pt; }
table.meta td.s { width: 10pt; }
.sign { width: 100%; margin-top: 26pt; }
.sign td { vertical-align: top; }
.sign .box { width: 210pt; text-align: center; font-size: 10.5pt; }
.sign .space { height: 52pt; }
.sign .name { font-weight: bold; text-decoration: underline; }
.sign .role { font-size: 9pt; color: #33475f; }
.verify { margin-top: 18pt; border-top: .7pt solid #cdd6e2; padding-top: 7pt; font-family: "DejaVu Sans", sans-serif; }
.verify td { vertical-align: middle; }
.verify .qr { width: 62pt; }
.verify .qr img { width: 56pt; height: 56pt; }
.verify .txt { font-size: 6.9pt; color: #55677d; line-height: 1.5; }
.verify .txt b { color: #14315c; font-size: 7.6pt; letter-spacing: .3pt; }
.badge-valid { display: inline-block; border: .8pt solid #1d7a4c; color: #1d7a4c; border-radius: 2pt;
  padding: 1pt 5pt; font-family: "DejaVu Sans", sans-serif; font-size: 7pt; letter-spacing: .5pt; }
"""

CERT_CSS = """
@page { size: A4 landscape; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "Liberation Serif", serif; color: #10161f; }
.page { width: 297mm; height: 210mm; padding: 12mm; }
.frame { width: 100%; height: 100%; border: 3pt solid #14315c; padding: 4mm; position: relative; }
.frame-inner { width: 100%; height: 100%; border: .8pt solid #b08d3f; padding: 12mm 16mm; text-align: center; position: relative; }
.cert-org { font-family: "DejaVu Sans", sans-serif; font-size: 9.5pt; letter-spacing: 3.5pt; text-transform: uppercase; color: #33475f; }
.cert-title { font-size: 40pt; letter-spacing: 10pt; text-transform: uppercase; color: #14315c; margin: 6mm 0 1mm; }
.cert-sub { font-family: "DejaVu Sans", sans-serif; font-size: 9pt; letter-spacing: 2pt; color: #b08d3f; text-transform: uppercase; }
.rule { width: 46mm; height: 1.6pt; background: #b08d3f; margin: 5mm auto; }
.cert-given { font-family: "DejaVu Sans", sans-serif; font-size: 9.5pt; color: #55677d; }
.cert-name { font-size: 30pt; font-weight: bold; color: #10161f; margin: 3mm 0 1mm; letter-spacing: .8pt; }
.name-line { width: 110mm; height: .8pt; background: #cdd6e2; margin: 0 auto 4mm; }
.cert-body { font-size: 12pt; line-height: 1.7; max-width: 190mm; margin: 0 auto; color: #1f2a37; }
.cert-body b { color: #14315c; }
.cert-foot { position: absolute; left: 16mm; right: 16mm; bottom: 12mm; }
.cert-foot table { width: 100%; }
.cert-foot td { vertical-align: bottom; }
.cert-sig { text-align: center; font-size: 10pt; width: 70mm; }
.cert-sig .line { height: 40pt; }
.cert-sig .nm { font-weight: bold; text-decoration: underline; }
.cert-sig .rl { font-size: 8.5pt; color: #55677d; }
.cert-qr { text-align: left; font-family: "DejaVu Sans", sans-serif; font-size: 6pt; color: #55677d;
  width: 62mm; line-height: 1.5; }
.cert-qr .u { word-break: break-all; color: #8a97a6; }
.cert-qr img { width: 23mm; height: 23mm; margin-bottom: 1mm; }
.cert-no { position: absolute; top: 8mm; right: 14mm; font-family: "DejaVu Sans", sans-serif; font-size: 7pt; color: #8a97a6; letter-spacing: .5pt; }
.medal { width: 22mm; height: 22mm; margin: 0 auto 2mm; border: 1.4pt solid #b08d3f; border-radius: 50%;
  line-height: 21mm; text-align: center; }
.medal span { font-family: "DejaVu Sans", sans-serif; font-size: 7.2pt; font-weight: bold;
  color: #b08d3f; letter-spacing: .8pt; }
"""

CARD_CSS = """
@page { size: 85.6mm 54mm; margin: 0; }
* { box-sizing: border-box; }
body { margin: 0; font-family: "DejaVu Sans", sans-serif; color: #10161f; }
.card { width: 85.6mm; height: 54mm; position: relative; overflow: hidden;
  background: #ffffff; }
.card-top { background: #14315c; color: #fff; padding: 2.6mm 3mm; }
.card-top .org { font-size: 7.4pt; font-weight: bold; letter-spacing: .5pt; }
.card-top .unit { font-size: 4.4pt; letter-spacing: .8pt; opacity: .85; margin-top: .4mm; }
.card-body { padding: 2.6mm 3mm; }
.card-photo { float: right; width: 14.4mm; height: 19.2mm; border: .4pt solid #b8c4d4; background: #eef2f7;
  text-align: center; font-size: 4pt; color: #8a97a6; padding-top: 8mm; margin-left: 2.4mm; }
.card-name { font-size: 8.4pt; font-weight: bold; color: #10161f; line-height: 1.25; }
.card-role { font-size: 5.6pt; color: #55677d; margin-top: .6mm; }
.card-rows { margin-top: 1.8mm; }
.card-rows table { border-collapse: collapse; }
.card-rows td { font-size: 5.2pt; padding: .35mm 0; vertical-align: top; }
.card-rows td.k { color: #8a97a6; width: 15mm; }
.card-rows td.v { color: #1f2a37; font-weight: bold; }
.card-foot { position: absolute; left: 3mm; right: 3mm; bottom: 2.2mm; }
.card-foot table { width: 100%; }
.card-foot td { vertical-align: bottom; }
.card-foot .q img { width: 9mm; height: 9mm; padding: 0.6mm 0.6mm 0 0; }
.card-foot .no { font-size: 4.2pt; color: #5c6b7d; text-align: right; letter-spacing: .3pt; }
"""

ENV = Environment(loader=BaseLoader(), autoescape=True, trim_blocks=True, lstrip_blocks=True)
ENV.filters["rupiah"] = rupiah
ENV.filters["terbilang"] = terbilang
ENV.filters["fdate"] = fmt_date
ENV.filters["drange"] = date_range


KOP_TMPL = """
<table class="kop"><tr>
  <td class="kop-logo">{% if logo %}<img src="{{ logo }}" alt="logo">{% else %}<div class="ph">LOGO</div>{% endif %}</td>
  <td class="kop-text">
    <div class="org" data-bind="inst_name">{{ p.name }}</div>
    <div class="unit" data-bind="inst_unit">{{ p.unit }}</div>
    <div class="addr"><span data-bind="inst_address">{{ p.address }}</span><br><span data-bind="inst_contact">{{ p.contact }}</span></div>
  </td>
  <td class="kop-logo"></td>
</tr></table>
"""

VERIFY_TMPL = """
<table class="verify"><tr>
  <td class="qr"><img src="{{ qr }}" alt="QR verifikasi"></td>
  <td class="txt">
    <b>DOKUMEN TERVERIFIKASI</b><br>
    Nomor: {{ serial }} &nbsp;·&nbsp; SHA-256: {{ payload_hash[:16] }}…<br>
    Pindai QR atau buka <b>{{ verify_url }}</b> untuk memeriksa keaslian dokumen ini.<br>
    Status: <span class="badge-valid">{{ status }}</span> &nbsp; Diterbitkan: {{ issued_long }}
  </td>
</tr></table>
"""


# ---------------------------------------------------------------- templates

SKAK = """
{{ kop|safe }}
<div class="doc-title" data-bind="judul">{{ (d.judul or "Surat Keterangan Aktif Kuliah") }}</div>
<div class="doc-number">Nomor: {{ serial }}</div>

<p data-bind="pembuka">{% if d.pembuka %}{{ d.pembuka|safe }}{% else %}Yang bertanda tangan di bawah ini, {{ p.signer_title }} {{ p.name }}, dengan ini menerangkan bahwa:{% endif %}</p>

<table class="meta">
  <tr><td class="k">Nama</td><td class="s">:</td><td><b data-bind="nama">{{ d.nama }}</b></td></tr>
  <tr><td class="k">NIM</td><td class="s">:</td><td data-bind="nim">{{ d.nim }}</td></tr>
  <tr><td class="k">Program Studi</td><td class="s">:</td><td data-bind="program_studi">{{ d.program_studi }}</td></tr>
  <tr><td class="k">Fakultas</td><td class="s">:</td><td data-bind="fakultas">{{ d.fakultas }}</td></tr>
  <tr><td class="k">Semester</td><td class="s">:</td><td data-bind="semester">{{ d.semester }}</td></tr>
  <tr><td class="k">Tahun Akademik</td><td class="s">:</td><td data-bind="tahun_akademik">{{ d.tahun_akademik }}</td></tr>
  <tr><td class="k">Status</td><td class="s">:</td><td><b>Aktif</b></td></tr>
</table>

<p data-bind="isi">{% if d.isi %}{{ d.isi|safe }}{% else %}Adalah benar mahasiswa aktif pada program studi tersebut di atas dan terdaftar pada
{{ d.semester }}, tahun akademik {{ d.tahun_akademik }}. Sepanjang pengetahuan kami, yang bersangkutan
berkelakuan baik dan tidak sedang menjalani sanksi akademik.{% endif %}</p>

<p>Surat keterangan ini diterbitkan untuk keperluan <b>{{ d.keperluan }}</b>.</p>

<p data-bind="penutup">{% if d.penutup %}{{ d.penutup|safe }}{% else %}Demikian surat keterangan ini dibuat dengan sebenarnya untuk dapat dipergunakan sebagaimana mestinya.{% endif %}</p>

<table class="sign"><tr>
  <td></td>
  <td class="box">
    <span data-bind="kota">{{ d.kota }}</span>, {{ issued_long }}<br>
    <span data-bind="signer_title">{{ p.signer_title }}</span>
    <div class="space"></div>
    <div class="name" data-bind="signer_name">{{ p.signer_name }}</div>
    <div class="role" data-bind="signer_id">{{ p.signer_id }}</div>
  </td>
</tr></table>

{{ verify|safe }}
"""

TRANSKRIP = """
{{ kop|safe }}
<div class="doc-title" data-bind="judul">{{ (d.judul or "Transkrip Nilai Akademik") }}</div>
<div class="doc-number">Nomor: {{ serial }}</div>

<table class="meta">
  <tr><td class="k">Nama</td><td class="s">:</td><td><b data-bind="nama">{{ d.nama }}</b></td></tr>
  <tr><td class="k">NIM</td><td class="s">:</td><td data-bind="nim">{{ d.nim }}</td></tr>
  <tr><td class="k">Program Studi</td><td class="s">:</td><td data-bind="program_studi">{{ d.program_studi }}</td></tr>
  <tr><td class="k">Fakultas</td><td class="s">:</td><td data-bind="fakultas">{{ d.fakultas }}</td></tr>
  <tr><td class="k">Angkatan</td><td class="s">:</td><td data-bind="angkatan">{{ d.angkatan }}</td></tr>
</table>

<table class="data">
  <thead><tr>
    <th style="width:14%">Kode</th><th style="width:44%">Mata Kuliah</th>
    <th style="width:9%;text-align:center">SKS</th><th style="width:10%;text-align:center">Nilai</th>
    <th style="width:11%;text-align:center">Bobot</th><th style="width:12%;text-align:center">Mutu</th>
  </tr></thead>
  <tbody>
  {% for row in d.mata_kuliah %}
    <tr>
      <td>{{ row.kode }}</td>
      <td>{{ row.nama }}</td>
      <td style="text-align:center">{{ row.sks }}</td>
      <td style="text-align:center">{{ row.nilai }}</td>
      <td style="text-align:center">{{ row.bobot }}</td>
      <td style="text-align:center">{{ row.mutu }}</td>
    </tr>
  {% endfor %}
  </tbody>
  <tfoot>
    <tr>
      <td colspan="2" style="text-align:right;font-weight:bold">Jumlah</td>
      <td style="text-align:center;font-weight:bold">{{ d.total_sks }}</td>
      <td colspan="2" style="text-align:right;font-weight:bold">Indeks Prestasi Kumulatif</td>
      <td style="text-align:center;font-weight:bold">{{ d.ipk }}</td>
    </tr>
  </tfoot>
</table>

<p>Transkrip ini memuat seluruh nilai yang telah ditempuh dan disahkan oleh {{ p.unit }}.
{{ d.catatan }}</p>

<table class="sign"><tr>
  <td></td>
  <td class="box">
    <span data-bind="kota">{{ d.kota }}</span>, {{ issued_long }}<br>
    <span data-bind="signer_title">{{ p.signer_title }}</span>
    <div class="space"></div>
    <div class="name" data-bind="signer_name">{{ p.signer_name }}</div>
    <div class="role" data-bind="signer_id">{{ p.signer_id }}</div>
  </td>
</tr></table>

{{ verify|safe }}
"""

KUITANSI = """
{{ kop|safe }}
<div class="doc-title" data-bind="judul">{{ (d.judul or "Kuitansi Pembayaran") }}</div>
<div class="doc-number">Nomor: {{ serial }}</div>

<table class="data" style="margin-bottom:0">
  <tr><td style="width:24%;background:#eef2f7;font-weight:bold">Diterima dari</td><td data-bind="diterima_dari">{{ d.diterima_dari }}</td></tr>
  <tr><td style="background:#eef2f7;font-weight:bold">Uang sejumlah</td><td><b>{{ d.jumlah|rupiah }}</b></td></tr>
  <tr><td style="background:#eef2f7;font-weight:bold">Terbilang</td><td><i>{{ d.jumlah|terbilang }}</i></td></tr>
  <tr><td style="background:#eef2f7;font-weight:bold">Untuk pembayaran</td><td data-bind="untuk">{{ d.untuk }}</td></tr>
  {% if d.no_referensi %}<tr><td style="background:#eef2f7;font-weight:bold">No. Referensi</td><td data-bind="no_referensi">{{ d.no_referensi }}</td></tr>{% endif %}
  <tr><td style="background:#eef2f7;font-weight:bold">Metode</td><td data-bind="metode">{{ d.metode }}</td></tr>
</table>

<table class="sign"><tr>
  <td class="box" style="text-align:left;width:auto">
    {% if p.bank_info %}<div style="font-size:8pt;color:#55677d;max-width:230pt">{{ p.bank_info }}</div>{% endif %}
  </td>
  <td class="box">
    <span data-bind="kota">{{ d.kota }}</span>, {{ issued_long }}<br>
    Penerima,
    <div class="space"></div>
    <div class="name" data-bind="signer_name">{{ p.signer_name }}</div>
    <div class="role">{{ p.signer_title }}</div>
  </td>
</tr></table>

{{ verify|safe }}
"""

SERTIFIKAT = """
<div class="page"><div class="frame"><div class="frame-inner">
  <div class="cert-no">No. {{ serial }}</div>
  <div class="medal"><span>{{ p.code }}</span></div>
  <div class="cert-org" data-bind="inst_name">{{ p.name }}</div>
  <div class="cert-title">Sertifikat</div>
  <div class="cert-sub" data-bind="jenis">{{ d.jenis }}</div>
  <div class="rule"></div>
  <div class="cert-given">Dengan bangga diberikan kepada</div>
  <div class="cert-name" data-bind="nama">{{ d.nama }}</div>
  <div class="name-line"></div>
  <div class="cert-body" data-bind="kalimat">
    {% if d.kalimat %}{{ d.kalimat|safe }}{% else %}atas partisipasinya sebagai <b>{{ d.peran }}</b> dalam kegiatan <b>{{ d.kegiatan }}</b>
    yang diselenggarakan oleh {{ p.name }} pada {{ d.tanggal_mulai|drange(d.tanggal_selesai) }}
    {% if d.lokasi %}di {{ d.lokasi }}{% endif %}{% if d.durasi %}, dengan total {{ d.durasi }} jam pelatihan{% endif %}.{% endif %}
  </div>

  <div class="cert-foot">
    <table><tr>
      <td class="cert-qr">
        <img src="{{ qr }}" alt="QR">
        <div class="u">{{ verify_display }}</div>
      </td>
      <td></td>
      <td class="cert-sig">
        <span data-bind="kota">{{ d.kota }}</span>, {{ issued_long }}<br>
        {{ p.signer_title }}
        <div class="line"></div>
        <div class="nm" data-bind="signer_name">{{ p.signer_name }}</div>
        <div class="rl" data-bind="signer_id">{{ p.signer_id }}</div>
      </td>
    </tr></table>
  </div>
</div></div></div>
"""

IDCARD = """
<div class="card">
  <div class="card-top">
    <div class="org" data-bind="inst_name">{{ p.name }}</div>
    <div class="unit" data-bind="inst_unit">{{ p.unit }}</div>
  </div>
  <div class="card-body">
    {% if photo %}<img class="card-photo" src="{{ photo }}" alt="foto">{% else %}<div class="card-photo">FOTO</div>{% endif %}
    <div class="card-name" data-bind="nama">{{ d.nama }}</div>
    <div class="card-role" data-bind="peran">{{ d.peran }}</div>
    <div class="card-rows">
      <table>
        <tr><td class="k">ID</td><td class="v" data-bind="id_number">{{ d.id_number }}</td></tr>
        <tr><td class="k">Unit</td><td class="v" data-bind="unit">{{ d.unit }}</td></tr>
        <tr><td class="k">Berlaku</td><td class="v">{{ d.berlaku_hingga|fdate(false) }}</td></tr>
      </table>
    </div>
  </div>
  <div class="card-foot">
    <table><tr>
      <td class="q"><img src="{{ qr }}" alt="QR"></td>
      <td class="no">{{ serial }}<br>{{ p.contact.split('·')[0].strip() if p.contact else '' }}</td>
    </tr></table>
  </div>
</div>
"""

INVOICE = """
{{ kop|safe }}
<div class="doc-title" data-bind="judul">{{ (d.judul or "Invoice") }}</div>
<div class="doc-number">Nomor: {{ serial }}</div>

<table style="width:100%;margin-bottom:10pt"><tr>
  <td style="width:50%;vertical-align:top;padding-right:14pt">
    <div style="font-family:'DejaVu Sans',sans-serif;font-size:8pt;letter-spacing:.6pt;color:#8a97a6;text-transform:uppercase">Ditagihkan kepada</div>
    <div style="font-size:11.5pt;font-weight:bold;margin-top:2pt" data-bind="klien">{{ d.klien }}</div>
    <div style="font-size:9.5pt;color:#33475f" data-bind="alamat_klien">{{ d.alamat_klien }}</div>
  </td>
  <td style="vertical-align:top">
    <table class="meta" style="margin:0">
      <tr><td class="k" style="width:74pt">Tanggal</td><td class="s">:</td><td>{{ issued_long }}</td></tr>
      <tr><td class="k" style="width:74pt">Jatuh tempo</td><td class="s">:</td><td>{{ d.jatuh_tempo|fdate }}</td></tr>
      <tr><td class="k" style="width:74pt">Status</td><td class="s">:</td><td style="white-space:nowrap"><b>BELUM DIBAYAR</b></td></tr>
    </table>
  </td>
</tr></table>

<table class="data">
  <thead><tr>
    <th style="width:6%">No</th><th>Deskripsi</th>
    <th style="width:9%;text-align:center">Qty</th>
    <th style="width:17%;text-align:right">Harga</th>
    <th style="width:18%;text-align:right">Jumlah</th>
  </tr></thead>
  <tbody>
  {% for it in d['items'] %}
    <tr>
      <td style="text-align:center">{{ loop.index }}</td>
      <td>{{ it.deskripsi }}</td>
      <td style="text-align:center">{{ it.qty }}</td>
      <td style="text-align:right">{{ it.harga|rupiah }}</td>
      <td style="text-align:right">{{ it.jumlah|rupiah }}</td>
    </tr>
  {% endfor %}
  </tbody>
</table>

<table style="width:100%"><tr>
  <td style="width:52%;vertical-align:top;padding-right:18pt">
    {% if p.bank_info %}<div style="font-size:9pt;color:#33475f;line-height:1.6"><b>Pembayaran:</b><br>{{ p.bank_info }}</div>{% endif %}
    {% if d.catatan %}<div style="font-size:9pt;color:#55677d;margin-top:6pt">{{ d.catatan }}</div>{% endif %}
  </td>
  <td style="vertical-align:top">
    <table style="width:100%;font-size:10pt">
      <tr><td style="padding:3pt 0">Subtotal</td><td style="text-align:right;padding:3pt 0">{{ d.subtotal|rupiah }}</td></tr>
      {% if d.diskon_persen %}<tr><td style="padding:3pt 0">Diskon ({{ d.diskon_persen }}%)</td><td style="text-align:right;padding:3pt 0">- {{ d.diskon_nilai|rupiah }}</td></tr>{% endif %}
      {% if d.pajak_persen %}<tr><td style="padding:3pt 0">PPN ({{ d.pajak_persen }}%)</td><td style="text-align:right;padding:3pt 0">{{ d.pajak_nilai|rupiah }}</td></tr>{% endif %}
      <tr><td style="padding:6pt 0;border-top:1.4pt solid #14315c;font-weight:bold">TOTAL</td>
          <td style="text-align:right;padding:6pt 0;border-top:1.4pt solid #14315c;font-weight:bold;font-size:12pt">{{ d.total|rupiah }}</td></tr>
    </table>
    <div style="font-size:8.5pt;color:#55677d;text-align:right;margin-top:2pt"><i>{{ d.total|terbilang }}</i></div>
  </td>
</tr></table>

<table class="sign"><tr>
  <td></td>
  <td class="box">
    <span data-bind="kota">{{ d.kota }}</span>, {{ issued_long }}<br>
    <span data-bind="signer_title">{{ p.signer_title }}</span>
    <div class="space"></div>
    <div class="name" data-bind="signer_name">{{ p.signer_name }}</div>
    <div class="role" data-bind="signer_id">{{ p.signer_id }}</div>
  </td>
</tr></table>

{{ verify|safe }}
"""

PENAWARAN = """
{{ kop|safe }}
<div class="doc-title" data-bind="judul">{{ (d.judul or "Surat Penawaran Harga") }}</div>
<div class="doc-number">Nomor: {{ serial }}</div>

<p>Kepada Yth.<br><b data-bind="kepada">{{ d.kepada }}</b><br><span data-bind="alamat">{{ d.alamat }}</span></p>

<p data-bind="pembuka">{% if d.pembuka %}{{ d.pembuka|safe }}{% else %}Dengan hormat, sehubungan dengan kebutuhan {{ d.perihal }}, kami mengajukan penawaran harga
sebagai berikut:{% endif %}</p>

<table class="data">
  <thead><tr>
    <th style="width:6%">No</th><th>Uraian</th>
    <th style="width:9%;text-align:center">Qty</th>
    <th style="width:17%;text-align:right">Harga Satuan</th>
    <th style="width:18%;text-align:right">Jumlah</th>
  </tr></thead>
  <tbody>
  {% for it in d['items'] %}
    <tr>
      <td style="text-align:center">{{ loop.index }}</td>
      <td>{{ it.deskripsi }}</td>
      <td style="text-align:center">{{ it.qty }}</td>
      <td style="text-align:right">{{ it.harga|rupiah }}</td>
      <td style="text-align:right">{{ it.jumlah|rupiah }}</td>
    </tr>
  {% endfor %}
  </tbody>
</table>

<table style="width:100%"><tr>
  <td style="width:54%;vertical-align:top;padding-right:18pt;font-size:9pt;color:#33475f;line-height:1.6">
    <b>Syarat &amp; Ketentuan:</b><br>
    {{ d.syarat|replace('\n', '<br>')|safe }}
  </td>
  <td style="vertical-align:top">
    <table style="width:100%;font-size:10pt">
      <tr><td style="padding:3pt 0">Subtotal</td><td style="text-align:right">{{ d.subtotal|rupiah }}</td></tr>
      {% if d.pajak_persen %}<tr><td style="padding:3pt 0">PPN ({{ d.pajak_persen }}%)</td><td style="text-align:right">{{ d.pajak_nilai|rupiah }}</td></tr>{% endif %}
      <tr><td style="padding:6pt 0;border-top:1.4pt solid #14315c;font-weight:bold">TOTAL</td>
          <td style="text-align:right;padding:6pt 0;border-top:1.4pt solid #14315c;font-weight:bold;font-size:12pt">{{ d.total|rupiah }}</td></tr>
    </table>
    <div style="font-size:8.5pt;color:#55677d;text-align:right"><i>{{ d.total|terbilang }}</i></div>
  </td>
</tr></table>

<p style="margin-top:10pt">{% if d.penutup %}{{ d.penutup|safe }}{% else %}Penawaran ini berlaku sampai dengan <b>{{ d.berlaku_hingga|fdate }}</b>.
Kami berharap penawaran ini dapat memenuhi kebutuhan Bapak/Ibu.{% endif %}</p>

<table class="sign"><tr>
  <td></td>
  <td class="box">
    <span data-bind="kota">{{ d.kota }}</span>, {{ issued_long }}<br>
    <span data-bind="signer_title">{{ p.signer_title }}</span>
    <div class="space"></div>
    <div class="name" data-bind="signer_name">{{ p.signer_name }}</div>
    <div class="role" data-bind="signer_id">{{ p.signer_id }}</div>
  </td>
</tr></table>

{{ verify|safe }}
"""

TMPL = {
    "skak": SKAK,
    "transkrip": TRANSKRIP,
    "kuitansi_akademik": KUITANSI,
    "sertifikat": SERTIFIKAT,
    "idcard": IDCARD,
    "invoice": INVOICE,
    "kuitansi_bisnis": KUITANSI,
    "penawaran": PENAWARAN,
}

CSS_MAP = {
    "skak": "A4",
    "transkrip": "A4",
    "kuitansi_akademik": "A4",
    "kuitansi_bisnis": "A4",
    "invoice": "A4",
    "penawaran": "A4",
    "sertifikat": "CERT",
    "idcard": "CARD",
}


def build_context(
    doc_type: str,
    payload: Dict[str, Any],
    profile: Dict[str, Any],
    serial: str,
    payload_hash: str,
    verify_base: str,
    logos_dir: str,
    status: str = "VALID",
) -> Dict[str, Any]:
    verify_url = f"{verify_base}/verify/{serial}"
    qr = qr_data_uri(verify_url, scale=4 if doc_type == "idcard" else 5)
    photo = payload.get("foto_data_uri") or ""
    p_eff = dict(profile or {})
    for src, dst in (("inst_name", "name"), ("inst_unit", "unit"), ("inst_address", "address"),
                     ("inst_contact", "contact"), ("inst_code", "code"),
                     ("signer_name", "signer_name"), ("signer_title", "signer_title"),
                     ("signer_id", "signer_id"), ("bank_info", "bank_info")):
        v = payload.get(src)
        if v not in (None, ""):
            p_eff[dst] = v
    ctx = {
        "d": payload,
        "p": p_eff,
        "serial": serial,
        "payload_hash": payload_hash,
        "verify_url": verify_url,
        "verify_display": verify_url.replace("https://", "").replace("http://", ""),
        "issued_long": today_long(),
        "logo": logo_uri(profile, logos_dir),
        "qr": qr,
        "photo": photo,
        "status": status,
    }
    ctx["kop"] = ENV.from_string(KOP_TMPL).render(logo=logo_uri(p_eff, logos_dir), p=p_eff)
    ctx["verify"] = ENV.from_string(VERIFY_TMPL).render(
        qr=qr, serial=serial, payload_hash=payload_hash,
        verify_url=verify_url, issued_long=ctx["issued_long"], status=status
    )
    return ctx


SCREEN_CSS = {
    "A4": """@media screen {
      html { background: #151b22; }
      body { width: 210mm; min-height: 297mm; margin: 0 auto; background: #fff;
             padding: 17mm 16mm 14mm 16mm; box-shadow: 0 0 0 1px #2a3441; }
    }""",
    "CERT": """@media screen {
      html { background: #151b22; }
      body { width: 297mm; min-height: 210mm; margin: 0 auto; background: #fff;
             box-shadow: 0 0 0 1px #2a3441; }
    }""",
    "CARD": """@media screen {
      html { background: #151b22; }
      body { width: 85.6mm; height: 54mm; margin: 0 auto; background: #fff;
             box-shadow: 0 0 0 1px #2a3441; }
    }""",
}


def render_html(doc_type: str, payload, profile, serial, payload_hash, verify_base, logos_dir, status="VALID") -> str:
    ctx = build_context(doc_type, payload, profile, serial, payload_hash, verify_base, logos_dir, status)
    css = SHARED_CSS + (CERT_CSS if CSS_MAP.get(doc_type) == "CERT" else CARD_CSS if CSS_MAP.get(doc_type) == "CARD" else "")
    # CSS kustom cetak di atas harus menang atas SHARED_CSS pada ukuran halaman
    if CSS_MAP.get(doc_type) == "CERT":
        css = CERT_CSS
    elif CSS_MAP.get(doc_type) == "CARD":
        css = CARD_CSS
    else:
        css = SHARED_CSS
    body = ENV.from_string(TMPL[doc_type]).render(**ctx)
    css = css + SCREEN_CSS.get(CSS_MAP.get(doc_type, "A4"), SCREEN_CSS["A4"])
    title = DOC_META.get(doc_type, {}).get("label", "Dokumen")
    return f"""<!DOCTYPE html><html lang="id"><head><meta charset="utf-8">
<title>{html.escape(title)} — {html.escape(serial)}</title>
<style>{css}</style></head><body>{body}</body></html>"""


def render_pdf(html_str: str, out_path: str) -> int:
    from weasyprint import HTML
    HTML(string=html_str, base_url="/").write_pdf(out_path)
    import os
    return os.path.getsize(out_path)