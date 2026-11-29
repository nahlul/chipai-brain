"""Membuat dokumen matriks hak akses (Pengunjung vs Admin) untuk laporan PKL."""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

OUT = Path("/root/chipai-brain/output")
DOCX = OUT / "Tabel_Hak_Akses_Trans_Koetaradja.docx"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

# (No, Kelompok, Aksi, Pengunjung, Admin)
ROWS = [
    ("A", "Akses Dasar"),
    ("1", "Login ke sistem", "✗", "✓"),
    ("2", "Logout dari sistem", "✗", "✓"),
    ("B", "Konten Berita"),
    ("3", "Melihat daftar dan detail berita", "✓", "✓"),
    ("4", "Menambah berita", "✗", "✓"),
    ("5", "Mengubah berita", "✗", "✓"),
    ("6", "Menghapus berita", "✗", "✓"),
    ("7", "Mengunggah gambar berita", "✗", "✓"),
    ("C", "Konten Galeri"),
    ("8", "Melihat galeri dokumentasi", "✓", "✓"),
    ("9", "Mengunggah foto galeri", "✗", "✓"),
    ("10", "Mengubah informasi foto", "✗", "✓"),
    ("11", "Menghapus foto galeri", "✗", "✓"),
    ("D", "Rute dan Halte"),
    ("12", "Melihat daftar koridor dan halte", "✓", "✓"),
    ("13", "Menambah rute/koridor", "✗", "✓"),
    ("14", "Mengubah rute/koridor", "✗", "✓"),
    ("15", "Menghapus rute/koridor", "✗", "✓"),
    ("16", "Menambah halte", "✗", "✓"),
    ("17", "Mengubah halte", "✗", "✓"),
    ("18", "Menghapus halte", "✗", "✓"),
    ("19", "Mengubah urutan halte dan arah", "✗", "✓"),
    ("E", "Fitur Pencarian"),
    ("20", "Mencari halte terdekat", "✓", "✓"),
    ("21", "Merencanakan perjalanan", "✓", "✓"),
    ("F", "Pengaturan Situs"),
    ("22", "Mengubah profil instansi (Tentang)", "✗", "✓"),
    ("23", "Mengubah kontak dan media sosial", "✗", "✓"),
    ("24", "Mengganti password admin", "✗", "✓"),
]

WIDTHS = [12, 68, 30, 30]  # total 140 mm


def set_font(run, size=11, bold=False, color=None):
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    run.font.size = Pt(size)
    run.bold = bold
    if color is not None:
        run.font.color.rgb = color


def cell_text(cell, text, bold=False, align=WD_ALIGN_PARAGRAPH.LEFT, size=11, color=None):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(2)
    pf.space_after = Pt(2)
    pf.line_spacing = 1.0
    set_font(p.add_run(text), size, bold, color)


def shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_color)
    tcPr.append(shd)


def table_borders(table, color="8A9BB4", size=6):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), str(size))
        el.set(qn("w:space"), "0")
        el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def fixed_layout(table):
    tblPr = table._tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(int(sum(WIDTHS) * 56.7)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    trPr.append(el)


def cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    trPr.append(el)


doc = Document()
sec = doc.sections[0]
sec.orientation = WD_ORIENT.PORTRAIT
sec.page_width = Mm(210)
sec.page_height = Mm(297)
sec.left_margin = Mm(35)
sec.right_margin = Mm(35)
sec.top_margin = Mm(25)
sec.bottom_margin = Mm(25)

# Judul
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(2)
set_font(p.add_run("TABEL HAK AKSES PENGGUNA"), 12, bold=True)

p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(8)
set_font(p.add_run("Website Trans Koetaradja — Dinas Perhubungan Aceh"), 11)

table = doc.add_table(rows=1, cols=4)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.autofit = False
fixed_layout(table)
table_borders(table)
set_widths_ok = abs(sum(WIDTHS) - 140) < 0.01
assert set_widths_ok, WIDTHS

for idx, w in enumerate(WIDTHS):
    table.columns[idx].width = Mm(w)

hdr = table.rows[0]
repeat_header(hdr)
cant_split(hdr)
for idx, label in enumerate(["No.", "Hak Akses / Aksi", "Pengunjung", "Admin"]):
    c = hdr.cells[idx]
    c.width = Mm(WIDTHS[idx])
    shade(c, "1B365D")
    cell_text(c, label, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, size=11, color=WHITE)

for entry in ROWS:
    if len(entry) == 2:
        # baris kelompok
        row = table.add_row()
        cant_split(row)
        merged = row.cells[0].merge(row.cells[3])
        shade(merged, "E8EDF4")
        cell_text(merged, entry[1], bold=True, size=10.5, color=NAVY)
        continue

    no, aksi, pengunjung, admin = entry
    row = table.add_row()
    cant_split(row)
    values = [no, aksi, pengunjung, admin]
    for idx, val in enumerate(values):
        c = row.cells[idx]
        c.width = Mm(WIDTHS[idx])
        center = idx in (0, 2, 3)
        cell_text(
            c,
            val,
            align=WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.LEFT,
            size=11,
        )

# Keterangan
p = doc.add_paragraph()
p.paragraph_format.space_before = Pt(8)
p.paragraph_format.space_after = Pt(0)
p.paragraph_format.line_spacing = 1.0
set_font(p.add_run("Keterangan: "), 10, bold=True)
set_font(p.add_run("✓ = memiliki hak akses;  ✗ = tidak memiliki hak akses."), 10)

p = doc.add_paragraph()
p.paragraph_format.space_after = Pt(0)
p.paragraph_format.line_spacing = 1.0
set_font(
    p.add_run(
        "Administrator memiliki seluruh hak akses pengunjung karena dapat membuka "
        "halaman publik, ditambah hak pengelolaan konten melalui panel admin."
    ),
    10,
)

doc.core_properties.title = "Tabel Hak Akses Pengguna - Trans Koetaradja"
doc.core_properties.author = "Nahlul Warsidi"
OUT.mkdir(parents=True, exist_ok=True)
doc.save(DOCX)
print(DOCX)
print(f"baris data: {sum(1 for r in ROWS if len(r) == 4)}, kelompok: {sum(1 for r in ROWS if len(r) == 2)}")
