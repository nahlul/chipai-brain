from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Dict, List, Optional

import pdfplumber
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_ROW_HEIGHT_RULE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Mm, Pt


ROOT = Path('/root/chipai-brain')
ASSETS = Path('/root/pkl_assets')
DEFAULT_OUT = ROOT / 'output' / 'Laporan_PKL_Pengembangan_Website_Trans_Koetaradja_2026.docx'
TMP_DIR = ROOT / 'output' / '.pkl_work'

STUDENT_NAME = 'Nahlul Warsidi'
NISN = '0096093420'
SCHOOL = 'SMK NEGERI 5 TELKOM BANDA ACEH'
SCHOOL_ADDRESS = 'Jl. Stadion H. Dimurthala No. 5, Kota Baru, Kecamatan Kuta Alam, Kota Banda Aceh, Aceh 23125'
PKL_PLACE = 'DINAS PERHUBUNGAN ACEH'
PKL_ADDRESS = 'Jl. T. Panglima Nyak Makam No. 12, Banda Aceh'
COMPETENCY = 'PENGEMBANGAN WEBSITE TRANS KOETARADJA'
TITLE = 'PENGEMBANGAN PORTAL INFORMASI PUBLIK DAN SISTEM MANAJEMEN RUTE LAYANAN BUS TRANS KOETARADJA BERBASIS WEB'

ROUTES_FALLBACK = [
    ('Blang Bintang', 51, 'Halte Masjid Raya Baiturrahman', 'Halte Bandara SIM'),
    ('Darussalam', 37, 'Halte Masjid Raya Baiturrahman', 'Halte Masjid Jamik Darussalam'),
    ('Lambaro', 37, 'Halte Masjid Raya Baiturrahman', 'Shelter Pasar Lambaro 2'),
    ('Malahayati', 35, 'Shelter Sp. Mesra', 'Shelter Gedung Amanah'),
    ('Mata Ie 1', 31, 'Halte Masjid Raya Baiturrahman', 'Halte Mata Ie 2'),
    ('Mata Ie 2', 38, 'Halte Masjid Raya Baiturrahman', 'Halte Mata Ie 2'),
    ('Meudiwana', 60, 'Halte Masjid Raya Baiturrahman', 'Shelter Mesjid Lampuuk'),
    ('Trans Campus', 16, 'Shelter Masjid Jamik', 'Shelter Masjid Jamik (loop)'),
    ('Ulee Kareng', 40, 'Halte Bandara SIM', 'Halte Keudah'),
    ('Ulee Lheue', 20, 'Halte Pelabuhan Ulee Lheue', 'Halte Barata'),
]


def load_routes() -> List[tuple]:
    data_file = ASSETS / 'routes.json'
    try:
        data = json.loads(data_file.read_text(encoding='utf-8'))
        rows = []
        for r in data:
            rows.append((r.get('nama', r.get('id', '-')), len(r.get('halte', [])), r.get('terminal_awal', '-'), r.get('terminal_akhir', '-')))
        if rows:
            return rows
    except Exception:
        pass
    return ROUTES_FALLBACK


ROUTES = load_routes()


def set_cell_shading(cell, fill: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn('w:shd'))
    if shd is None:
        shd = OxmlElement('w:shd')
        tc_pr.append(shd)
    shd.set(qn('w:fill'), fill)


def set_cell_margins(cell, top=80, start=100, bottom=80, end=100):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in('w:tcMar')
    if tc_mar is None:
        tc_mar = OxmlElement('w:tcMar')
        tc_pr.append(tc_mar)
    for m, v in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = tc_mar.find(qn(f'w:{m}'))
        if node is None:
            node = OxmlElement(f'w:{m}')
            tc_mar.append(node)
        node.set(qn('w:w'), str(v))
        node.set(qn('w:type'), 'dxa')


def set_cell_width(cell, width_mm: float):
    """Set a cell width in millimeters (1 mm = 56.7 twips)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_w = tc_pr.find(qn('w:tcW'))
    if tc_w is None:
        tc_w = OxmlElement('w:tcW')
        tc_pr.append(tc_w)
    tc_w.set(qn('w:w'), str(round(width_mm * 56.7)))
    tc_w.set(qn('w:type'), 'dxa')


def set_table_widths(table, widths_mm):
    """Lock table grid and all cells to millimeter-accurate widths."""
    table.autofit = False
    for idx, width_mm in enumerate(widths_mm):
        table.columns[idx].width = Mm(width_mm)
        for row in table.rows:
            set_cell_width(row.cells[idx], width_mm)
    assert abs(sum(widths_mm) - 140) < 0.01, f'table width must equal 140 mm, got {sum(widths_mm)}'


def set_repeat_table_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    tbl_header = OxmlElement('w:tblHeader')
    tbl_header.set(qn('w:val'), 'true')
    tr_pr.append(tbl_header)


def add_page_field(paragraph):
    run = paragraph.add_run()
    fld_begin = OxmlElement('w:fldChar')
    fld_begin.set(qn('w:fldCharType'), 'begin')
    instr = OxmlElement('w:instrText')
    instr.set(qn('xml:space'), 'preserve')
    instr.text = ' PAGE '
    fld_sep = OxmlElement('w:fldChar')
    fld_sep.set(qn('w:fldCharType'), 'separate')
    text = OxmlElement('w:t')
    text.text = '1'
    fld_end = OxmlElement('w:fldChar')
    fld_end.set(qn('w:fldCharType'), 'end')
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(text)
    run._r.append(fld_end)


def set_page_numbering(section, fmt: Optional[str] = None, start: Optional[int] = None):
    sect_pr = section._sectPr
    pg = sect_pr.find(qn('w:pgNumType'))
    if pg is None:
        pg = OxmlElement('w:pgNumType')
        sect_pr.append(pg)
    if fmt:
        pg.set(qn('w:fmt'), fmt)
    if start is not None:
        pg.set(qn('w:start'), str(start))


def set_font(run, size=12, bold=False, italic=False, name='Times New Roman'):
    run.font.name = name
    run._element.rPr.rFonts.set(qn('w:eastAsia'), name)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


def format_paragraph(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=True, before=0, after=0, line=1.5, keep=False):
    pf = p.paragraph_format
    pf.alignment = align
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    if first_indent:
        pf.first_line_indent = Cm(1.25)
    else:
        pf.first_line_indent = Cm(0)
    if keep:
        pf.keep_with_next = True
    return p


def add_p(doc, text='', *, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first_indent=True, before=0, after=0, line=1.5, bold=False, italic=False, size=12, keep=False):
    p = doc.add_paragraph()
    format_paragraph(p, align, first_indent, before, after, line, keep)
    r = p.add_run(text)
    set_font(r, size=size, bold=bold, italic=italic)
    return p


def add_heading(doc, text, *, level=1, number=None):
    if number:
        text = f'{number}. {text}'
    p = doc.add_paragraph()
    format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT if level > 1 else WD_ALIGN_PARAGRAPH.CENTER, False, before=8 if level == 1 else 5, after=3, line=1.5, keep=True)
    r = p.add_run(text)
    set_font(r, size=12 if level > 1 else 12, bold=True)
    return p


def add_chapter(doc, text, *, page_break_before=False):
    p = doc.add_paragraph()
    format_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, False, before=0, after=6, line=1.5, keep=True)
    p.paragraph_format.page_break_before = page_break_before
    r = p.add_run(text.upper())
    set_font(r, size=12, bold=True)
    return p


def find_heading_page(texts: List[str], heading: str, start=0, last=False) -> Optional[int]:
    """Find a rendered heading as a full PDF text line, not a TOC mention."""
    target = re.sub(r'\s+', ' ', heading).strip().lower()
    hits = []
    for i, text in enumerate(texts):
        if i < start:
            continue
        lines = [re.sub(r'\s+', ' ', line).strip().lower() for line in text.splitlines()]
        if target in lines:
            hits.append(i + 1)
    return (hits[-1] if last and hits else hits[0] if hits else None)


def add_subheading(doc, letter, text):
    return add_heading(doc, text, level=2, number=letter)


def add_list(doc, items, *, numbered=False, size=12):
    for idx, text in enumerate(items, start=1):
        prefix = f'{idx}. ' if numbered else '• '
        p = doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, False, before=0, after=0, line=1.5)
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.45)
        r = p.add_run(prefix + text)
        set_font(r, size=size)


def add_named_list(doc, items, *, size=12):
    for text in items:
        p = doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, False, before=0, after=0, line=1.5)
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.45)
        r = p.add_run(text)
        set_font(r, size=size)


def add_table(doc, headers, rows, widths=None, font_size=9.5):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'
    table.autofit = False
    hdr = table.rows[0]
    set_repeat_table_header(hdr)
    for i, h in enumerate(headers):
        cell = hdr.cells[i]
        set_cell_shading(cell, 'D9EAF7')
        set_cell_margins(cell)
        if widths:
            set_cell_width(cell, widths[i])
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(str(h))
        set_font(r, size=font_size, bold=True)
    for row_data in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row_data):
            cell = cells[i]
            set_cell_margins(cell)
            if widths:
                set_cell_width(cell, widths[i])
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            r = p.add_run(str(value))
            set_font(r, size=font_size)
        tr_pr = table.rows[-1]._tr.get_or_add_trPr()
        tr_pr.append(OxmlElement('w:cantSplit'))
    if widths:
        set_table_widths(table, widths)
    else:
        set_table_widths(table, [140])
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def add_caption(doc, text):
    p = doc.add_paragraph()
    format_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, False, before=2, after=2, line=1.0, keep=True)
    r = p.add_run(text)
    set_font(r, size=10, bold=True)
    return p


def add_table_caption(doc, text):
    """Academic convention: table caption precedes the table."""
    return add_caption(doc, text)


def add_placeholder(doc, label, height_cm=4.5):
    table = doc.add_table(rows=1, cols=1)
    table.style = 'Table Grid'
    table.autofit = False
    row = table.rows[0]
    row.height = Cm(height_cm)
    row.height_rule = WD_ROW_HEIGHT_RULE.AT_LEAST
    cell = row.cells[0]
    set_cell_shading(cell, 'F2F5F7')
    set_cell_margins(cell, 100, 100, 100, 100)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    r = p.add_run(f'[ TEMPAT {label.upper()} ]')
    set_font(r, size=10, italic=True)
    doc.add_paragraph().paragraph_format.space_after = Pt(0)
    return table


def set_document_defaults(doc):
    sec = doc.sections[0]
    sec.page_width = Mm(210)
    sec.page_height = Mm(297)
    sec.left_margin = Mm(40)
    sec.right_margin = Mm(30)
    sec.top_margin = Mm(30)
    sec.bottom_margin = Mm(30)
    sec.header_distance = Mm(15)
    sec.footer_distance = Mm(15)

    normal = doc.styles['Normal']
    normal.font.name = 'Times New Roman'
    normal._element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)

    doc.core_properties.title = TITLE
    doc.core_properties.subject = 'Laporan Praktik Kerja Lapangan Rekayasa Perangkat Lunak'
    doc.core_properties.author = STUDENT_NAME
    doc.core_properties.keywords = 'PKL, RPL, Trans Koetaradja, Dinas Perhubungan Aceh'


def configure_footer(section, mode: str):
    section.footer.is_linked_to_previous = False
    footer = section.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.clear()
    add_page_field(p)
    for r in p.runs:
        set_font(r, size=10)
    if mode == 'roman':
        set_page_numbering(section, 'lowerRoman', 1)
    elif mode == 'arabic':
        set_page_numbering(section, 'decimal', 1)


def new_section(doc, mode: str):
    section = doc.add_section(WD_SECTION.NEW_PAGE)
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = Mm(40)
    section.right_margin = Mm(30)
    section.top_margin = Mm(30)
    section.bottom_margin = Mm(30)
    section.header_distance = Mm(15)
    section.footer_distance = Mm(15)
    configure_footer(section, mode)
    return section


def add_front_heading(doc, text, page_break=False):
    p = doc.add_paragraph()
    format_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, False, before=0, after=8, line=1.5, keep=True)
    if page_break:
        p.paragraph_format.page_break_before = True
    r = p.add_run(text.upper())
    set_font(r, size=12, bold=True)
    return p


def add_toc_entry(doc, text, page='000', indent=0):
    p = doc.add_paragraph()
    format_paragraph(p, WD_ALIGN_PARAGRAPH.LEFT, False, before=0, after=0, line=1.0)
    p.paragraph_format.left_indent = Cm(indent)
    p.paragraph_format.right_indent = Cm(0)
    p.paragraph_format.tab_stops.add_tab_stop(Mm(140), alignment=WD_TAB_ALIGNMENT.RIGHT, leader=WD_TAB_LEADER.DOTS)
    r = p.add_run(text)
    set_font(r, size=11, bold=indent == 0)
    r2 = p.add_run('\t' + str(page))
    set_font(r2, size=11)
    return p


def add_cover(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    if (ASSETS / 'image1.png').exists():
        run = p.add_run()
        run.add_picture(str(ASSETS / 'image1.png'), width=Cm(3.2))
    for text, size, bold in [
        ('LAPORAN PELAKSANAAN', 14, True),
        ('PRAKTIK KERJA LAPANGAN (PKL)', 14, True),
        ('', 12, False),
        ('Lokasi:', 12, False),
        (PKL_PLACE, 12, True),
        ('', 12, False),
        ('Materi Kompetensi:', 12, False),
        (COMPETENCY, 12, True),
        ('', 12, False),
        ('Oleh:', 12, False),
        (STUDENT_NAME, 12, True),
        (f'NISN: {NISN}', 12, False),
        ('REKAYASA PERANGKAT LUNAK', 12, True),
        ('', 12, False),
        ('', 12, False),
        (SCHOOL, 12, True),
        ('Jl. Stadion H. Dimurthala No. 5,', 12, False),
        ('Kota Baru, Kecamatan Kuta Alam', 12, False),
        ('23125 Kota Banda Aceh, Aceh', 12, False),
        ('', 12, False),
        ('2026', 12, False),
    ]:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2 if text else 0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(text)
        set_font(r, size=size, bold=bold)


def add_approval(doc):
    add_front_heading(doc, 'LEMBAR PENGESAHAN')
    add_p(doc, 'LAPORAN PELAKSANAAN PRAKTIK KERJA LAPANGAN', align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0, bold=True)
    add_p(doc, 'PENGEMBANGAN WEBSITE TRANS KOETARADJA PADA DINAS PERHUBUNGAN ACEH', align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0, bold=True)
    add_p(doc, '', align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0)
    add_p(doc, 'Disusun oleh:', align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0)
    add_p(doc, STUDENT_NAME, align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0, bold=True)
    add_p(doc, f'NISN: {NISN}', align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0)
    add_p(doc, 'REKAYASA PERANGKAT LUNAK', align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0, bold=True)
    add_p(doc, '', align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0)
    add_p(doc, 'Telah disahkan dan disetujui pada [TANGGAL PENGESAHAN].', align=WD_ALIGN_PARAGRAPH.CENTER, first_indent=False, line=1.0)
    add_p(doc, 'Disahkan oleh:', align=WD_ALIGN_PARAGRAPH.LEFT, first_indent=False, line=1.0)
    table = doc.add_table(rows=1, cols=2)
    table.style = 'Table Grid'
    table.autofit = False
    labels = [
        'Pembimbing Sekolah\n\n\nZakiah Hasanah, S.Pd., Gr.\nNIP. 1990081142025212035',
        'Pembimbing Lapangan\n\n\nAlfaa Tihah, S.Kom.\nNIK. 1994403282020121007',
    ]
    for i, cell in enumerate(table.rows[0].cells):
        set_cell_width(cell, 70)
        set_cell_margins(cell, 100, 120, 100, 120)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(0)
        for j, line in enumerate(labels[i].split('\n')):
            if j:
                p.add_run().add_break()
            r = p.add_run(line)
            set_font(r, size=10, bold=j == 0)
    add_p(doc, '', first_indent=False, line=1.0)
    table2 = doc.add_table(rows=1, cols=2)
    table2.style = 'Table Grid'
    table2.autofit = False
    labels2 = [
        'Menyetujui,\nKepala Sekolah\n\n\nAnas, S.Ag., MA\nNIP. 197512122002121006',
        'Mengetahui,\nKetua Program Keahlian RPL\n\n\nAzizah Lubis, S.Pd., Gr.\nNIPPPK. 199808122024212024',
    ]
    for i, cell in enumerate(table2.rows[0].cells):
        set_cell_width(cell, 70)
        set_cell_margins(cell, 100, 120, 100, 120)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.space_after = Pt(0)
        for j, line in enumerate(labels2[i].split('\n')):
            if j:
                p.add_run().add_break()
            r = p.add_run(line)
            set_font(r, size=10, bold=j == 0 or j == 1)


def add_preface(doc):
    add_front_heading(doc, 'KATA PENGANTAR', page_break=True)
    paras = [
        'Puji syukur ke hadirat Allah SWT yang telah memberikan rahmat dan karunia-Nya sehingga laporan Praktik Kerja Lapangan (PKL) ini dapat diselesaikan. Laporan ini disusun sebagai bentuk pertanggungjawaban atas pelaksanaan PKL pada Dinas Perhubungan Aceh, khususnya kegiatan pengembangan website Trans Koetaradja.',
        'Pelaksanaan PKL memberikan kesempatan kepada penulis untuk menerapkan pengetahuan dan keterampilan Rekayasa Perangkat Lunak dalam lingkungan kerja nyata. Selama kegiatan berlangsung, penulis mempelajari proses analisis kebutuhan, perancangan antarmuka, pengembangan fitur, pengelolaan data, pengujian, serta penyusunan dokumentasi sistem informasi transportasi publik.',
        'Penulis mengucapkan terima kasih yang sebesar-besarnya kepada:',
    ]
    for t in paras:
        add_p(doc, t)
    add_list(doc, [
        'Kepala SMK Negeri 5 Telkom Banda Aceh yang telah memberikan kesempatan kepada penulis untuk melaksanakan PKL.',
        'Ibu Zakiah Hasanah, S.Pd., Gr. selaku pembimbing sekolah yang telah memberikan arahan, bimbingan, dan evaluasi selama pelaksanaan PKL.',
        'Ibu Alfaa Tihah, S.Kom. selaku pembimbing lapangan di Dinas Perhubungan Aceh yang telah memberikan bimbingan, masukan, dan pengalaman kerja selama proses pengembangan website Trans Koetaradja.',
        'Seluruh pegawai dan staf Dinas Perhubungan Aceh yang telah membantu penulis dalam memperoleh informasi serta memahami lingkungan kerja.',
        'Orang tua, keluarga, dan teman-teman yang selalu memberikan dukungan moral maupun material.',
    ])
    add_p(doc, 'Penulis menyadari bahwa laporan ini masih memiliki kekurangan. Oleh karena itu, kritik dan saran yang membangun sangat diharapkan untuk penyempurnaan laporan ini. Semoga laporan ini dapat memberikan manfaat bagi penulis, sekolah, Dinas Perhubungan Aceh, dan pembaca.', after=6)
    add_p(doc, 'Banda Aceh, Oktober 2026', align=WD_ALIGN_PARAGRAPH.RIGHT, first_indent=False, line=1.0)
    add_p(doc, 'Penyusun,', align=WD_ALIGN_PARAGRAPH.RIGHT, first_indent=False, line=1.0)
    add_p(doc, '\n\n' + STUDENT_NAME, align=WD_ALIGN_PARAGRAPH.RIGHT, first_indent=False, line=1.0)


def add_toc(doc, pages: Dict[str, str]):
    add_front_heading(doc, 'DAFTAR ISI', page_break=True)
    entries = [
        ('LEMBAR PENGESAHAN', pages.get('LEMBAR PENGESAHAN', '000'), 0),
        ('KATA PENGANTAR', pages.get('KATA PENGANTAR', '000'), 0),
        ('DAFTAR ISI', pages.get('DAFTAR ISI', '000'), 0),
        ('DAFTAR TABEL', pages.get('DAFTAR TABEL', '000'), 0),
        ('DAFTAR GAMBAR', pages.get('DAFTAR GAMBAR', '000'), 0),
        ('BAB I  PENDAHULUAN', pages.get('BAB I  PENDAHULUAN', '000'), 0),
        ('A. Latar Belakang', pages.get('A. Latar Belakang', '000'), 1),
        ('B. Tujuan', pages.get('B. Tujuan', '000'), 1),
        ('C. Manfaat', pages.get('C. Manfaat', '000'), 1),
        ('BAB II  PELAKSANAAN KEGIATAN', pages.get('BAB II  PELAKSANAAN KEGIATAN', '000'), 0),
        ('A. Tempat dan Waktu', pages.get('A. Tempat dan Waktu', '000'), 1),
        ('B. Struktur Organisasi', pages.get('B. Struktur Organisasi', '000'), 1),
        ('C. Denah Ruangan', pages.get('C. Denah Ruangan', '000'), 1),
        ('D. Tugas Pokok dan Fungsi', pages.get('D. Tugas Pokok dan Fungsi', '000'), 1),
        ('E. Sejarah Singkat Instansi', pages.get('E. Sejarah Singkat Instansi', '000'), 1),
        ('BAB III  HASIL DAN PEMBAHASAN', pages.get('BAB III  HASIL DAN PEMBAHASAN', '000'), 0),
        ('A. Hasil Kegiatan', pages.get('A. Hasil Kegiatan', '000'), 1),
        ('B. Pembahasan', pages.get('B. Pembahasan', '000'), 1),
        ('BAB IV  PENUTUP', pages.get('BAB IV  PENUTUP', '000'), 0),
        ('A. Kesimpulan', pages.get('A. Kesimpulan', '000'), 1),
        ('B. Saran', pages.get('B. Saran', '000'), 1),
        ('DAFTAR PUSTAKA', pages.get('DAFTAR PUSTAKA', '000'), 0),
        ('LAMPIRAN', pages.get('LAMPIRAN', '000'), 0),
    ]
    for text, page, indent in entries:
        add_toc_entry(doc, text, page, indent)


def add_list_of_tables(doc, pages):
    add_front_heading(doc, 'DAFTAR TABEL', page_break=True)
    for text in ['Tabel 3.1 Hak Akses Pengguna', 'Tabel 3.2 Daftar Koridor dan Jumlah Halte']:
        add_toc_entry(doc, text, pages.get(text, '000'), 0)


def add_list_of_figures(doc, pages):
    add_front_heading(doc, 'DAFTAR GAMBAR', page_break=True)
    captions = [
        'Gambar 2.1 Struktur Organisasi Dinas Perhubungan Aceh',
        'Gambar 2.2 Denah Ruang/Lokasi PKL Dinas Perhubungan Aceh',
        'Gambar 3.1 Alur Pengembangan Website Trans Koetaradja',
        'Gambar 3.2 Arsitektur Sistem',
        'Gambar 3.3 Halaman Beranda Website',
        'Gambar 3.4 Halaman Penjelajah Koridor',
        'Gambar 3.5 Halaman Perencana Perjalanan',
        'Gambar 3.6 Halaman Cari Halte Terdekat',
        'Gambar 3.7 Panel Admin Dashboard',
        'Gambar 3.8 Panel Admin Kelola Rute dan Halte',
    ]
    for text in captions:
        add_toc_entry(doc, text, pages.get(text, '000'), 0)


def add_bab_i(doc):
    add_chapter(doc, 'BAB I  PENDAHULUAN')
    add_subheading(doc, 'A', 'Latar Belakang')
    for t in [
        'Sekolah Menengah Kejuruan (SMK) merupakan satuan pendidikan yang mempersiapkan peserta didik agar memiliki pengetahuan, keterampilan, dan sikap kerja sesuai dengan kebutuhan dunia usaha dan dunia industri. Pembelajaran di sekolah perlu dilengkapi dengan pengalaman langsung di lapangan agar peserta didik mampu memahami penerapan kompetensi secara nyata.',
        'Praktik Kerja Lapangan (PKL) menjadi salah satu kegiatan pembelajaran yang mempertemukan pengetahuan yang diperoleh di sekolah dengan proses kerja profesional. Melalui PKL, peserta didik Rekayasa Perangkat Lunak dapat berlatih melakukan analisis kebutuhan, perancangan sistem, pengembangan aplikasi, pengujian, dokumentasi, dan komunikasi kerja.',
        'Dinas Perhubungan Aceh memiliki peran dalam penyelenggaraan pelayanan transportasi dan penyediaan informasi perhubungan bagi masyarakat. Salah satu layanan transportasi publik yang dikelola di wilayah Aceh adalah Trans Koetaradja. Informasi mengenai koridor, halte, jadwal, serta panduan perjalanan perlu disajikan secara terstruktur agar mudah dipahami masyarakat.',
        'Berdasarkan kebutuhan tersebut, dalam kegiatan PKL penulis mengambil materi kompetensi Pengembangan Website Trans Koetaradja. Website yang dikembangkan menyediakan portal informasi publik, penjelajah koridor, pencari halte terdekat, perencana perjalanan multi-koridor, serta panel admin untuk mengelola data rute dan halte. Sistem ini diharapkan dapat membantu penyampaian informasi transportasi secara lebih terpusat, jelas, dan mudah diakses.',
    ]:
        add_p(doc, t)
    add_subheading(doc, 'B', 'Tujuan')
    add_p(doc, 'Tujuan pelaksanaan PKL dan pengembangan website Trans Koetaradja adalah sebagai berikut:')
    add_list(doc, [
        'Menerapkan kompetensi Rekayasa Perangkat Lunak yang telah dipelajari di sekolah ke dalam pekerjaan pengembangan sistem berbasis web.',
        'Menganalisis kebutuhan informasi transportasi publik yang diperlukan oleh masyarakat dan pengelola layanan.',
        'Mengembangkan antarmuka website yang informatif, responsif, dan dapat digunakan pada perangkat desktop maupun perangkat bergerak.',
        'Membangun fitur pengelolaan data koridor, halte, jadwal, dan informasi pendukung Trans Koetaradja secara terstruktur.',
        'Menguji fungsi website serta menyusun dokumentasi hasil pengembangan sebagai bentuk pertanggungjawaban kegiatan PKL.',
    ], numbered=True)
    add_subheading(doc, 'C', 'Manfaat')
    add_heading(doc, '1. Bagi Siswa', level=3)
    add_list(doc, [
        'Meningkatkan keterampilan teknis dalam pengembangan website menggunakan teknologi frontend, backend, basis data, dan pemetaan digital.',
        'Memperoleh pengalaman dalam menyelesaikan masalah pengembangan perangkat lunak secara bertahap dan terukur.',
        'Meningkatkan kemampuan komunikasi, kerja sama, disiplin, tanggung jawab, dan penyesuaian diri di lingkungan kerja.',
    ])
    add_heading(doc, '2. Bagi Sekolah', level=3)
    add_list(doc, [
        'Menjadi bahan evaluasi untuk melihat kesesuaian kompetensi yang diajarkan dengan kebutuhan pekerjaan di lapangan.',
        'Memperkuat hubungan kerja sama antara sekolah dan Dinas Perhubungan Aceh.',
        'Memberikan contoh hasil kerja peserta didik yang dapat menjadi referensi pembelajaran Rekayasa Perangkat Lunak.',
    ])
    add_heading(doc, '3. Bagi Dinas Perhubungan Aceh', level=3)
    add_list(doc, [
        'Membantu menyediakan media informasi publik mengenai layanan Trans Koetaradja.',
        'Menyediakan rancangan pengelolaan data koridor dan halte yang lebih terpusat serta mudah diperbarui.',
        'Memberikan dasar pengembangan lanjutan untuk peningkatan kualitas informasi transportasi berbasis teknologi.',
    ])


def add_bab_ii(doc):
    add_chapter(doc, 'BAB II  PELAKSANAAN KEGIATAN', page_break_before=True)
    add_subheading(doc, 'A', 'Tempat dan Waktu')
    add_p(doc, 'Tempat pelaksanaan Praktik Kerja Lapangan adalah sebagai berikut:')
    add_named_list(doc, [
        f'Tempat: {PKL_PLACE}',
        f'Alamat: {PKL_ADDRESS}',
        'Bidang kegiatan: pengembangan dan pengelolaan informasi berbasis website.',
        'Materi kompetensi: Pengembangan Website Trans Koetaradja.',
        'Waktu: dilaksanakan selama lima bulan, mulai tanggal 8 Juni sampai dengan 31 Oktober 2026.',
    ])
    add_subheading(doc, 'B', 'Struktur Organisasi')
    add_p(doc, 'Struktur organisasi Dinas Perhubungan Aceh menunjukkan pembagian tugas dan tanggung jawab dalam penyelenggaraan urusan pemerintahan bidang perhubungan. Pada kegiatan PKL, penulis melaksanakan tugas pengembangan website dengan memperoleh arahan dari pembimbing sekolah dan pembimbing lapangan.')
    add_placeholder(doc, 'FOTO/DIAGRAM STRUKTUR ORGANISASI DINAS PERHUBUNGAN ACEH', 5.0)
    add_caption(doc, 'Gambar 2.1 Struktur Organisasi Dinas Perhubungan Aceh')
    add_subheading(doc, 'C', 'Denah Ruangan')
    add_p(doc, 'Denah ruangan digunakan untuk menunjukkan lokasi pelaksanaan kegiatan PKL dan posisi ruang kerja yang digunakan selama proses pengembangan website. Denah dapat dilengkapi oleh penulis berdasarkan kondisi ruangan yang sebenarnya.')
    add_placeholder(doc, 'FOTO/DENAH RUANG ATAU LOKASI PKL', 4.5)
    add_caption(doc, 'Gambar 2.2 Denah Ruang/Lokasi PKL Dinas Perhubungan Aceh')
    add_subheading(doc, 'D', 'Tugas Pokok dan Fungsi')
    add_p(doc, 'Dinas Perhubungan Aceh mempunyai tugas menyelenggarakan urusan pemerintahan bidang perhubungan. Dalam pelaksanaannya, tugas tersebut mencakup perumusan kebijakan, perencanaan, pembinaan, pengaturan, pengawasan, serta pelayanan pada sektor perhubungan darat, laut, dan udara sesuai ketentuan yang berlaku.')
    add_p(doc, 'Fungsi yang berkaitan dengan kegiatan perhubungan antara lain:')
    add_list(doc, [
        'Menyusun dan melaksanakan kebijakan teknis di bidang perhubungan.',
        'Mengkoordinasikan penyelenggaraan lalu lintas dan angkutan jalan.',
        'Mengembangkan sarana, prasarana, jaringan, dan simpul transportasi.',
        'Meningkatkan keselamatan, ketertiban, kelancaran, dan keterpaduan sistem transportasi.',
        'Menyelenggarakan pelayanan informasi perhubungan kepada masyarakat.',
    ])
    add_p(doc, 'Dalam kegiatan PKL, tugas penulis berfokus pada pengembangan website Trans Koetaradja, meliputi:')
    add_list(doc, [
        'Menganalisis kebutuhan informasi publik dan kebutuhan pengelolaan rute.',
        'Merancang tampilan antarmuka halaman publik dan panel admin.',
        'Mengembangkan fitur penjelajah koridor, pencari halte terdekat, dan perencana perjalanan.',
        'Mengelola integrasi data koridor, halte, jadwal, serta koordinat lokasi.',
        'Melakukan pengujian fungsi dan memperbaiki kesalahan yang ditemukan.',
        'Menyusun dokumentasi hasil pengembangan website.',
    ])
    add_subheading(doc, 'E', 'Sejarah Singkat Instansi')
    for t in [
        'Dinas Perhubungan Aceh merupakan perangkat daerah yang melaksanakan urusan pemerintahan bidang perhubungan di wilayah Aceh. Berdasarkan sejarah kelembagaan perhubungan di Aceh, terjadi beberapa perubahan organisasi, mulai dari Kantor Inspeksi Lalu Lintas dan Angkutan Jalan hingga penyatuan unsur perhubungan darat, laut, dan udara dalam lingkungan kantor wilayah Departemen Perhubungan.',
        'Perkembangan kelembagaan tersebut kemudian mengalami penyesuaian melalui kebijakan pemerintah daerah. Berdasarkan Qanun Aceh Nomor 13 Tahun 2016 dan Peraturan Gubernur Aceh Nomor 118 Tahun 2016, Dinas Perhubungan Aceh ditetapkan sebagai perangkat daerah tipe A yang menyelenggarakan urusan pemerintahan bidang perhubungan.',
        'Trans Koetaradja mulai beroperasi secara resmi pada 2 Mei 2016 dengan koridor awal yang menghubungkan Pusat Kota, yaitu kawasan Masjid Raya Baiturrahman, dengan kawasan Darussalam. Layanan ini berkembang menjadi salah satu transportasi publik penting di Banda Aceh dan Aceh Besar. Dinas Perhubungan Aceh melalui unit terkait mengelola operasional serta pengembangan layanan transportasi massal tersebut.',
        'Perkembangan layanan Trans Koetaradja membutuhkan penyampaian informasi rute dan halte yang mudah diakses. Oleh sebab itu, pengembangan website menjadi salah satu bentuk pemanfaatan teknologi informasi untuk mendukung transparansi informasi, kemudahan perencanaan perjalanan, dan pengelolaan data layanan secara lebih teratur.',
    ]:
        add_p(doc, t)


def add_bab_iii(doc):
    add_chapter(doc, 'BAB III  HASIL DAN PEMBAHASAN', page_break_before=True)
    add_subheading(doc, 'A', 'Hasil Kegiatan')
    add_p(doc, f'Selama pelaksanaan PKL di {PKL_PLACE}, penulis mengembangkan website Trans Koetaradja sebagai media informasi publik dan sistem manajemen data rute. Hasil kegiatan yang telah dikerjakan meliputi:')
    add_list(doc, [
        'Analisis kebutuhan pengguna, meliputi kebutuhan masyarakat sebagai pengguna informasi dan kebutuhan admin sebagai pengelola data.',
        'Perancangan struktur halaman, navigasi, komponen antarmuka, dan alur penggunaan website.',
        'Pengembangan halaman publik untuk informasi berita, galeri, kontak, tentang layanan, jadwal, koridor, dan halte.',
        'Pengembangan fitur penjelajah koridor yang menampilkan urutan halte dan informasi arah perjalanan.',
        'Pengembangan fitur perencana perjalanan multi-koridor dengan pilihan halte asal, halte tujuan, jadwal, dan panduan transit.',
        'Pengembangan fitur pencarian halte terdekat berdasarkan lokasi pengguna dan perhitungan jarak Haversine.',
        'Pengembangan panel admin untuk mengelola konten serta CRUD dan pengurutan koridor/halte secara dinamis.',
        'Pengujian alur login admin, pengelolaan data, tampilan responsif, serta sinkronisasi data publik dengan data backend.',
    ])
    add_placeholder(doc, 'SCREENSHOT ALUR PENGEMBANGAN ATAU DOKUMENTASI KEGIATAN', 4.2)
    add_caption(doc, 'Gambar 3.1 Alur Pengembangan Website Trans Koetaradja')
    add_subheading(doc, 'B', 'Pembahasan')
    add_p(doc, 'Pembahasan pada bab ini menjelaskan proses pengembangan website Trans Koetaradja, teknologi yang digunakan, rancangan sistem, fitur yang dihasilkan, serta pengujian yang dilakukan selama kegiatan PKL.')
    add_heading(doc, '1. Gambaran Umum Sistem', level=3)
    add_p(doc, 'Website Trans Koetaradja merupakan sistem informasi berbasis web yang terdiri atas sisi publik dan sisi administrasi. Sisi publik menyediakan informasi yang dapat diakses masyarakat tanpa login. Sisi administrasi digunakan oleh pengguna yang berwenang untuk memperbarui konten, koridor, halte, jadwal, dan data pendukung lainnya.')
    add_heading(doc, '2. Teknologi yang Digunakan', level=3)
    add_table(doc, ['Komponen', 'Teknologi', 'Keterangan'], [
        ('Frontend', 'React.js, Tailwind CSS', 'Membangun komponen antarmuka dan halaman yang responsif.'),
        ('Backend', 'FastAPI Python', 'Menyediakan API, autentikasi, pengelolaan data, dan layanan backend.'),
        ('Database', 'MongoDB', 'Menyimpan data berita, galeri, pengaturan, admin, koridor, halte, dan jadwal.'),
        ('Pemetaan', 'Leaflet, OpenStreetMap', 'Menampilkan peta dan titik lokasi halte.'),
        ('Routing', 'OSRM dan algoritma pencarian', 'Mendukung perhitungan rute serta perencanaan perjalanan.'),
        ('Deployment', 'Ubuntu Server, systemd', 'Menjalankan service backend dan frontend pada server.'),
    ], widths=[28, 42, 70])
    add_placeholder(doc, 'DIAGRAM ARSITEKTUR SISTEM', 4.0)
    add_caption(doc, 'Gambar 3.2 Arsitektur Sistem')
    add_heading(doc, '3. Fitur Halaman Publik', level=3)
    add_p(doc, 'Halaman publik dirancang untuk menyajikan informasi Trans Koetaradja secara sederhana dan mudah dipahami. Pengguna dapat melihat informasi layanan, membaca berita, melihat galeri, membuka informasi koridor, mencari halte, serta merencanakan perjalanan.')
    add_list(doc, [
        'Beranda: menampilkan informasi utama dan akses cepat menuju fitur layanan.',
        'Informasi layanan: menjelaskan identitas, kontak, jadwal operasional, dan informasi pendukung Trans Koetaradja.',
        'Penjelajah koridor: menampilkan nama koridor, arah perjalanan, urutan halte, dan informasi jadwal.',
        'Cari halte terdekat: meminta izin lokasi pengguna lalu menghitung jarak ke halte terdekat menggunakan koordinat.',
        'Perencana perjalanan: mencari panduan dari halte asal menuju halte tujuan, termasuk kemungkinan perpindahan koridor.',
        'Tampilan responsif: menyesuaikan ukuran layar desktop, tablet, dan smartphone.',
    ])
    add_placeholder(doc, 'SCREENSHOT HALAMAN BERANDA', 4.3)
    add_caption(doc, 'Gambar 3.3 Halaman Beranda Website')
    add_placeholder(doc, 'SCREENSHOT HALAMAN PENJELAJAH KORIDOR', 4.3)
    add_caption(doc, 'Gambar 3.4 Halaman Penjelajah Koridor')
    add_placeholder(doc, 'SCREENSHOT HALAMAN PERENCANA PERJALANAN', 4.3)
    add_caption(doc, 'Gambar 3.5 Halaman Perencana Perjalanan')
    add_placeholder(doc, 'SCREENSHOT HALAMAN CARI HALTE TERDEKAT', 4.3)
    add_caption(doc, 'Gambar 3.6 Halaman Cari Halte Terdekat')
    add_heading(doc, '4. Fitur Panel Admin', level=3)
    add_p(doc, 'Panel admin digunakan untuk mengelola data website secara terpusat. Akses panel dilindungi dengan autentikasi berbasis cookie dan hanya dapat digunakan oleh admin yang memiliki kredensial yang sah.')
    add_table_caption(doc, 'Tabel 3.1 Hak Akses Pengguna')
    add_table(doc, ['Peran', 'Hak Akses'], [
        ('Masyarakat/pengunjung', 'Melihat informasi publik, koridor, halte, jadwal, peta, serta menggunakan pencarian halte dan perencana perjalanan.'),
        ('Admin', 'Login, mengelola berita, galeri, kontak, pengaturan, data koridor, arah perjalanan, halte, jadwal, koordinat, dan urutan halte.'),
        ('Pembimbing/pengelola', 'Melakukan pemeriksaan, memberikan arahan, serta memvalidasi informasi yang ditampilkan dalam sistem.'),
    ], widths=[35, 105])
    add_placeholder(doc, 'SCREENSHOT PANEL ADMIN DASHBOARD', 4.3)
    add_caption(doc, 'Gambar 3.7 Panel Admin Dashboard')
    add_placeholder(doc, 'SCREENSHOT PANEL ADMIN KELOLA RUTE DAN HALTE', 4.3)
    add_caption(doc, 'Gambar 3.8 Panel Admin Kelola Rute dan Halte')
    add_heading(doc, '5. Pengelolaan Data Koridor dan Halte', level=3)
    add_p(doc, 'Data koridor disimpan pada backend dan digunakan bersama oleh halaman publik dan panel admin. Dengan pendekatan tersebut, perubahan urutan halte, penambahan halte, pengeditan data, penghapusan data, serta pengaturan jadwal dapat diterapkan pada sumber data yang sama dan ditampilkan kembali pada website publik.')
    route_rows = []
    for idx, (name, count, start, end) in enumerate(ROUTES, 1):
        route_rows.append((idx, name, count, f'{start} – {end}'))
    add_table_caption(doc, 'Tabel 3.2 Daftar Koridor dan Jumlah Halte')
    add_table(doc, ['No.', 'Koridor', 'Jumlah Halte', 'Terminal/Arah Utama'], route_rows, widths=[12, 34, 26, 68], font_size=8.8)
    add_heading(doc, '6. Metode Pencarian Halte dan Perjalanan', level=3)
    add_p(doc, 'Fitur pencarian halte terdekat menggunakan koordinat lintang dan bujur dari browser. Sistem menghitung jarak antara posisi pengguna dan setiap halte menggunakan rumus Haversine, kemudian mengurutkan hasil berdasarkan jarak terdekat. Apabila izin lokasi tidak tersedia, pengguna tetap dapat memilih halte secara manual.')
    add_p(doc, 'Fitur perencana perjalanan menggunakan data koridor yang tersedia. Sistem mencocokkan halte asal dan tujuan, memeriksa keterhubungan halte dalam koridor, serta mencari kemungkinan perpindahan koridor. Hasil pencarian kemudian ditampilkan sebagai panduan perjalanan yang berisi koridor, halte naik, halte turun, dan titik transit apabila diperlukan.')
    add_heading(doc, '7. Pengujian Sistem', level=3)
    add_table(doc, ['No.', 'Skenario Pengujian', 'Hasil yang Diharapkan', 'Status'], [
        (1, 'Membuka halaman publik', 'Halaman tampil dan navigasi dapat digunakan.', 'Berhasil'),
        (2, 'Login admin dengan data benar', 'Admin masuk ke dashboard.', 'Berhasil'),
        (3, 'Login admin dengan data salah', 'Sistem menolak akses dan menampilkan pesan kesalahan.', 'Berhasil'),
        (4, 'Menambah dan mengedit halte', 'Data tersimpan dan muncul pada daftar halte.', 'Berhasil'),
        (5, 'Mengubah urutan halte', 'Urutan baru tersimpan dan digunakan halaman publik.', 'Berhasil'),
        (6, 'Mencari halte terdekat', 'Halte diurutkan berdasarkan jarak pengguna.', 'Berhasil pada secure context'),
        (7, 'Merencanakan perjalanan', 'Rute dan panduan transit ditampilkan.', 'Berhasil'),
        (8, 'Membuka website pada perangkat kecil', 'Layout tetap terbaca dan dapat digunakan.', 'Berhasil'),
    ], widths=[12, 44, 60, 24], font_size=8.8)
    add_heading(doc, '8. Kendala dan Solusi', level=3)
    add_list(doc, [
        'Kendala perbedaan data rute antara frontend dan backend diatasi dengan menggunakan data koridor live dari API sebagai sumber utama halaman publik.',
        'Kendala perubahan urutan halte yang dapat tertimpa saat server dimulai diatasi dengan pengaturan seed data yang hanya berjalan ketika koleksi rute masih kosong.',
        'Kendala autentikasi cookie ketika website diakses melalui host berbeda diatasi dengan penyesuaian resolusi URL backend berdasarkan host yang digunakan pengguna.',
        'Akses GPS pada IP publik HTTP diblokir browser modern. Fitur telah diberi pesan yang menjelaskan kebutuhan HTTPS, sedangkan pada secure context pencarian lokasi dapat berjalan.',
    ])


def add_bab_iv(doc):
    add_chapter(doc, 'BAB IV  PENUTUP', page_break_before=True)
    add_subheading(doc, 'A', 'Kesimpulan')
    add_p(doc, 'Berdasarkan pelaksanaan Praktik Kerja Lapangan dan hasil pengembangan yang telah dilakukan, dapat disimpulkan bahwa website Trans Koetaradja berhasil dikembangkan sebagai portal informasi publik dan sistem manajemen data rute berbasis web.')
    add_list(doc, [
        'Website menyediakan informasi layanan, berita, galeri, koridor, halte, jadwal, dan informasi kontak yang dapat diakses oleh masyarakat.',
        'Fitur penjelajah koridor membantu pengguna memahami urutan halte dan arah perjalanan pada setiap koridor.',
        'Fitur pencarian halte terdekat dan perencana perjalanan membantu pengguna menemukan halte serta menyusun panduan perjalanan multi-koridor.',
        'Panel admin menyediakan pengelolaan data koridor dan halte, termasuk tambah, edit, hapus, pengurutan, jadwal, koordinat, serta pengaturan arah perjalanan.',
        'Pengalaman PKL meningkatkan kemampuan penulis dalam analisis kebutuhan, pengembangan frontend dan backend, pengelolaan database, pengujian, dokumentasi, serta komunikasi profesional.',
    ], numbered=True)
    add_subheading(doc, 'B', 'Saran')
    add_p(doc, 'Agar website dapat dikembangkan lebih lanjut, beberapa saran yang dapat diberikan adalah sebagai berikut:')
    add_list(doc, [
        'Menggunakan domain dan koneksi HTTPS agar permintaan izin lokasi GPS dapat berjalan pada perangkat pengguna secara normal.',
        'Menambahkan integrasi pelacakan posisi bus secara real-time apabila data GPS armada tersedia.',
        'Menambahkan fitur notifikasi perubahan jadwal, gangguan layanan, dan pengumuman penting kepada pengguna.',
        'Meningkatkan pemantauan performa, pencadangan database, serta pengaturan hak akses admin secara lebih rinci.',
        'Melakukan evaluasi usability secara berkala berdasarkan masukan masyarakat dan petugas pengelola layanan.',
    ], numbered=True)


def add_references(doc):
    add_front_heading(doc, 'DAFTAR PUSTAKA', page_break=True)
    refs = [
        'Dinas Perhubungan Aceh. (2026). Sejarah Dinas Perhubungan Aceh. https://dishub.acehprov.go.id/sejarah/',
        'Dinas Perhubungan Aceh. (2026). Informasi publik dan tugas pokok Dinas Perhubungan Aceh. https://ppid.acehprov.go.id/',
        'Kementerian Perhubungan Republik Indonesia. (2024). Jejak transportasi di ujung barat Indonesia: Trans Koetaradja. https://www.dephub.go.id/',
        'React Team. (2026). React documentation. https://react.dev/',
        'FastAPI. (2026). FastAPI documentation. https://fastapi.tiangolo.com/',
        'MongoDB. (2026). MongoDB documentation. https://www.mongodb.com/docs/',
        'Leaflet. (2026). Leaflet documentation. https://leafletjs.com/',
        'OpenStreetMap Foundation. (2026). OpenStreetMap documentation. https://www.openstreetmap.org/',
    ]
    for ref in refs:
        p = doc.add_paragraph()
        format_paragraph(p, WD_ALIGN_PARAGRAPH.JUSTIFY, False, before=0, after=4, line=1.15)
        p.paragraph_format.left_indent = Cm(1.0)
        p.paragraph_format.first_line_indent = Cm(-1.0)
        r = p.add_run(ref)
        set_font(r, size=11)


def add_appendix(doc):
    add_front_heading(doc, 'LAMPIRAN', page_break=True)
    add_p(doc, 'Lampiran berikut dapat dilengkapi oleh penulis sesuai dokumentasi kegiatan PKL dan hasil pengembangan website yang dimiliki:')
    add_list(doc, [
        'Surat pengantar dan surat penerimaan PKL.',
        'Jurnal atau logbook kegiatan PKL.',
        'Dokumentasi foto kegiatan di lokasi PKL.',
        'Screenshot halaman publik website Trans Koetaradja.',
        'Screenshot panel admin dan pengelolaan rute/halte.',
        'Dokumentasi pengujian sistem.',
    ])
    for label in ['DOKUMENTASI FOTO KEGIATAN PKL', 'SCREENSHOT WEBSITE PUBLIK', 'SCREENSHOT PANEL ADMIN', 'DOKUMEN PENDUKUNG LAINNYA']:
        add_placeholder(doc, label, 4.0)


def build_document(path: Path, pages: Optional[Dict[str, str]] = None):
    pages = pages or {}
    doc = Document()
    set_document_defaults(doc)
    add_cover(doc)
    front = new_section(doc, 'roman')
    add_approval(doc)
    add_preface(doc)
    add_toc(doc, pages)
    add_list_of_tables(doc, pages)
    add_list_of_figures(doc, pages)
    body = new_section(doc, 'arabic')
    add_bab_i(doc)
    add_bab_ii(doc)
    add_bab_iii(doc)
    add_bab_iv(doc)
    add_references(doc)
    add_appendix(doc)
    # ensure the body section starts with Arabic page 1 and front section uses Roman
    set_page_numbering(front, 'lowerRoman', 1)
    set_page_numbering(body, 'decimal', 1)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(path)


def render_pdf(docx_path: Path) -> Path:
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    outdir = TMP_DIR / 'pdf'
    outdir.mkdir(parents=True, exist_ok=True)
    for f in outdir.glob('*'):
        f.unlink()
    subprocess.run(['soffice', '--headless', '--convert-to', 'pdf', '--outdir', str(outdir), str(docx_path)], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    pdf_path = outdir / (docx_path.stem + '.pdf')
    if not pdf_path.exists():
        raise FileNotFoundError(pdf_path)
    return pdf_path


def page_texts(pdf_path: Path) -> List[str]:
    with pdfplumber.open(pdf_path) as pdf:
        return [page.extract_text() or '' for page in pdf.pages]


def find_page(texts: List[str], needles: List[str], start=0, last=False) -> Optional[int]:
    hits = []
    for i, text in enumerate(texts):
        if i < start:
            continue
        if all(n.lower() in text.lower() for n in needles):
            hits.append(i + 1)
    return (hits[-1] if last and hits else hits[0] if hits else None)


def roman(n: int) -> str:
    vals = [(1000, 'm'), (900, 'cm'), (500, 'd'), (400, 'cd'), (100, 'c'), (90, 'xc'), (50, 'l'), (40, 'xl'), (10, 'x'), (9, 'ix'), (5, 'v'), (4, 'iv'), (1, 'i')]
    out = ''
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def calculate_pages(texts: List[str]) -> Dict[str, str]:
    # Find the rendered chapter heading as a full line, not the TOC mention.
    body_start = find_heading_page(texts, 'BAB I PENDAHULUAN', start=0, last=True) or 1
    # Physical page immediately before the body chapter is the last front-matter page.
    front_last = body_start - 1

    result: Dict[str, str] = {}
    front_titles = ['LEMBAR PENGESAHAN', 'KATA PENGANTAR', 'DAFTAR ISI', 'DAFTAR TABEL', 'DAFTAR GAMBAR']
    for title in front_titles:
        p = find_heading_page(texts, title, start=0, last=False)
        if p and p <= front_last:
            result[title] = roman(max(1, p - 1))
        else:
            result[title] = '000'

    def body_num(p):
        return str(p - body_start + 1)

    body_map = {
        'BAB I  PENDAHULUAN': ['BAB I', 'PENDAHULUAN'],
        'A. Latar Belakang': ['A. Latar Belakang'],
        'B. Tujuan': ['B. Tujuan'],
        'C. Manfaat': ['C. Manfaat'],
        'BAB II  PELAKSANAAN KEGIATAN': ['BAB II', 'PELAKSANAAN KEGIATAN'],
        'A. Tempat dan Waktu': ['A. Tempat dan Waktu'],
        'B. Struktur Organisasi': ['B. Struktur Organisasi'],
        'C. Denah Ruangan': ['C. Denah Ruangan'],
        'D. Tugas Pokok dan Fungsi': ['D. Tugas Pokok dan Fungsi'],
        'E. Sejarah Singkat Instansi': ['E. Sejarah Singkat Instansi'],
        'BAB III  HASIL DAN PEMBAHASAN': ['BAB III', 'HASIL DAN PEMBAHASAN'],
        'A. Hasil Kegiatan': ['A. Hasil Kegiatan'],
        'B. Pembahasan': ['B. Pembahasan'],
        'BAB IV  PENUTUP': ['BAB IV', 'PENUTUP'],
        'A. Kesimpulan': ['A. Kesimpulan'],
        'B. Saran': ['B. Saran'],
        'DAFTAR PUSTAKA': ['DAFTAR PUSTAKA'],
        'LAMPIRAN': ['LAMPIRAN'],
    }
    for key in body_map:
        p = find_heading_page(texts, key, start=body_start - 1, last=False)
        result[key] = body_num(p) if p else '000'

    table_titles = [
        'Tabel 3.1 Hak Akses Pengguna',
        'Tabel 3.2 Daftar Koridor dan Jumlah Halte',
    ]
    for key in table_titles:
        p = find_heading_page(texts, key, start=body_start - 1, last=False)
        result[key] = body_num(p) if p else '000'

    figure_titles = [
        'Gambar 2.1 Struktur Organisasi Dinas Perhubungan Aceh',
        'Gambar 2.2 Denah Ruang/Lokasi PKL Dinas Perhubungan Aceh',
        'Gambar 3.1 Alur Pengembangan Website Trans Koetaradja',
        'Gambar 3.2 Arsitektur Sistem',
        'Gambar 3.3 Halaman Beranda Website',
        'Gambar 3.4 Halaman Penjelajah Koridor',
        'Gambar 3.5 Halaman Perencana Perjalanan',
        'Gambar 3.6 Halaman Cari Halte Terdekat',
        'Gambar 3.7 Panel Admin Dashboard',
        'Gambar 3.8 Panel Admin Kelola Rute dan Halte',
    ]
    for key in figure_titles:
        p = find_heading_page(texts, key, start=body_start - 1, last=False)
        result[key] = body_num(p) if p else '000'
    result['_body_start_physical'] = str(body_start)
    result['_front_last_physical'] = str(front_last)
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default=str(DEFAULT_OUT))
    args = parser.parse_args()
    out = Path(args.output)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    first = TMP_DIR / 'Laporan_PKL_draft.docx'
    build_document(first, {})
    pdf1 = render_pdf(first)
    pages = calculate_pages(page_texts(pdf1))
    pages.pop('_body_start_physical', None)
    pages.pop('_front_last_physical', None)
    (TMP_DIR / 'calculated_pages.json').write_text(json.dumps(pages, ensure_ascii=False, indent=2), encoding='utf-8')
    build_document(out, pages)
    pdf2 = render_pdf(out)
    final_pages = calculate_pages(page_texts(pdf2))
    (TMP_DIR / 'final_calculated_pages.json').write_text(json.dumps(final_pages, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({
        'output': str(out),
        'pdf_preview': str(pdf2),
        'pages': len(page_texts(pdf2)),
        'calculated_pages': final_pages,
    }, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
