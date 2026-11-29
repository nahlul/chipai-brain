from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml.ns import qn

OUT = '/root/chipai-brain/output/Daftar_Isi_PKL_Alqis_Human.docx'

doc = Document()
sec = doc.sections[0]
sec.page_width = Cm(21)
sec.page_height = Cm(29.7)
sec.top_margin = Cm(2.5)
sec.bottom_margin = Cm(2.5)
sec.left_margin = Cm(3.0)
sec.right_margin = Cm(2.5)

normal = doc.styles['Normal']
normal.font.name = 'Times New Roman'
normal._element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
normal.font.size = Pt(12)
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)


def run(p, text, bold=False, underline=False, size=12):
    r = p.add_run(text)
    r.bold = bold
    r.underline = underline
    r.font.name = 'Times New Roman'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    r.font.size = Pt(size)
    return r


# Title
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_after = Pt(24)
run(p, 'DAFTAR ISI', bold=True, underline=True, size=14)

# (label, page, indent_cm, bold, leader)
entries = [
    ('HALAMAN PENGESAHAN LAPORAN IDENTITAS SISWA DAN DUNIA KERJA', None, 0.0, False),
    ('DAFTAR NILAI PESERTA DIDIK', None, 0.0, False),
    ('KATA PENGANTAR', '5', 0.0, True),
    ('DAFTAR ISI', '6', 0.0, True),
    ('DAFTAR LAMPIRAN', '7', 0.0, True),
    ('DAFTAR GAMBAR', '8', 0.0, True),
    ('BAB I PENDAHULUAN', '8', 0.0, True),
    ('LATAR BELAKANG PEMILIHAN TEMPAT PKL', '8', 0.5, False),
    ('TUJUAN DAN MANFAAT', '8', 0.5, False),
    ('WAKTU DAN AKTIVITAS PELAKSANAAN', '9', 0.5, False),
    ('BAB II PROFIL DUNIA KERJA', '9', 0.0, True),
    ('SEJARAH RINGKAS DUNIA KERJA', '9', 0.5, False),
    ('STRUKTUR ORGANISASI DUNIA KERJA', '10', 0.5, False),
    ('ANALISIS BIDANG USAHA DUNIA KERJA', '10', 0.5, False),
    ('BAB III KETERKAITAN KOMPETENSI DENGAN DUNIA KERJA', '10', 0.0, True),
    ('SOP DAN BUDAYA KERJA SESUAI JURNAL KEGIATAN PKL', '10', 0.5, False),
    ('SOFT SKILL YANG DIBUTUHKAN DUNIA KERJA', '11', 0.5, False),
    ('RELEVANSI KOMPETENSI DARI SEKOLAH DENGAN DUNIA KERJA', '11', 0.5, False),
    ('BAB IV PENUTUP', '13', 0.0, True),
    ('PRAKTIK BAIK DI DUNIA KERJA', '13', 0.5, False),
    ('KESIMPULAN DAN SARAN', '13', 0.5, False),
    ('CATATAN KEGIATAN PRAKTIK KERJA LAPANGAN (PKL)', '16', 0.0, True),
    ('LAMPIRAN', None, 0.0, True),
]

for label, page, indent, bold in entries:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.left_indent = Cm(indent)
    pf.first_line_indent = Cm(0)
    pf.space_before = Pt(0)
    pf.space_after = Pt(6)
    pf.line_spacing = 1.0
    if page is not None:
        pf.tab_stops.add_tab_stop(Cm(15.5), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        run(p, label, bold=bold)
        p.add_run('\t')
        run(p, page, bold=False)
    else:
        run(p, label, bold=bold)

doc.save(OUT)
print(OUT)