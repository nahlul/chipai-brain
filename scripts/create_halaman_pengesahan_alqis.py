from docx import Document
from docx.shared import Cm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.section import WD_SECTION

OUT = '/root/chipai-brain/output/Halaman_Pengesahan_PKL_Alqis_Human.docx'

def set_cell_borders(cell, **kwargs):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcBorders = tcPr.first_child_found_in('w:tcBorders')
    if tcBorders is None:
        tcBorders = OxmlElement('w:tcBorders')
        tcPr.append(tcBorders)
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        if edge in kwargs:
            tag = 'w:{}'.format(edge)
            element = tcBorders.find(qn(tag))
            if element is None:
                element = OxmlElement(tag)
                tcBorders.append(element)
            for key in ['val', 'sz', 'space', 'color']:
                if key in kwargs[edge]:
                    element.set(qn('w:{}'.format(key)), str(kwargs[edge][key]))

def set_cell_margins(cell, top=80, start=80, bottom=80, end=80):
    tc = cell._tc
    tcPr = tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in('w:tcMar')
    if tcMar is None:
        tcMar = OxmlElement('w:tcMar')
        tcPr.append(tcMar)
    for m, v in [('top', top), ('start', start), ('bottom', bottom), ('end', end)]:
        node = tcMar.find(qn('w:' + m))
        if node is None:
            node = OxmlElement('w:' + m)
            tcMar.append(node)
        node.set(qn('w:w'), str(v))
        node.set(qn('w:type'), 'dxa')

def set_row_height(row, height_twips):
    trPr = row._tr.get_or_add_trPr()
    trHeight = OxmlElement('w:trHeight')
    trHeight.set(qn('w:val'), str(height_twips))
    trHeight.set(qn('w:hRule'), 'atLeast')
    trPr.append(trHeight)

def set_cell_width(cell, width_cm):
    tcPr = cell._tc.get_or_add_tcPr()
    tcW = tcPr.first_child_found_in('w:tcW')
    if tcW is None:
        tcW = OxmlElement('w:tcW')
        tcPr.append(tcW)
    tcW.set(qn('w:w'), str(int(width_cm * 567)))
    tcW.set(qn('w:type'), 'dxa')

def fmt_paragraph(p, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=0, line=1.0):
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.line_spacing = line
    return p

def add_text(cell, text, bold=False, size=12, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=0):
    p = cell.paragraphs[0] if len(cell.paragraphs) == 1 and not cell.paragraphs[0].text else cell.add_paragraph()
    fmt_paragraph(p, align, before, after)
    r = p.add_run(text)
    r.bold = bold
    r.font.name = 'Times New Roman'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    r.font.size = Pt(size)
    return p

def add_body(text, bold=False, size=12, before=0, after=0):
    p = doc.add_paragraph()
    fmt_paragraph(p, WD_ALIGN_PARAGRAPH.CENTER, before, after)
    r = p.add_run(text)
    r.bold = bold
    r.font.name = 'Times New Roman'
    r._element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    r.font.size = Pt(size)
    return p

def clear_cell(cell):
    cell.text = ''
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    return p

def no_borders(table):
    for row in table.rows:
        for cell in row.cells:
            set_cell_borders(cell, top={'val':'nil'}, left={'val':'nil'}, bottom={'val':'nil'}, right={'val':'nil'}, insideH={'val':'nil'}, insideV={'val':'nil'})
            set_cell_margins(cell, 70, 100, 70, 100)


doc = Document()
section = doc.sections[0]
section.page_width = Cm(21)
section.page_height = Cm(29.7)
section.top_margin = Cm(2.2)
section.bottom_margin = Cm(2.0)
section.left_margin = Cm(2.5)
section.right_margin = Cm(2.5)

styles = doc.styles
normal = styles['Normal']
normal.font.name = 'Times New Roman'
normal._element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
normal.font.size = Pt(12)

# Header block
add_body('HALAMAN PENGESAHAN', bold=True, size=14, after=2)
add_body('Laporan Praktik Kerja Lapangan (PKL)', size=12, after=16)
add_body('ALQIS HUMAN', bold=True, size=12, after=1)
add_body('NISN: 0086507964', size=12, after=12)
add_body('BENGKEL AMIR BUBUT', bold=True, size=12, after=14)
add_body('Disetujui dan disahkan oleh:', size=12, after=10)

# Signature grid
sig = doc.add_table(rows=5, cols=2)
sig.alignment = WD_TABLE_ALIGNMENT.CENTER
sig.autofit = False
for row in sig.rows:
    for cell in row.cells:
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_width(cell, 7.7)
no_borders(sig)

# Roles
for c, text in zip(sig.rows[0].cells, ['Guru Pembimbing', 'Pembimbing Dunia Kerja']):
    clear_cell(c); add_text(c, text, size=12, after=0)
set_row_height(sig.rows[0], 360)
# signature space
for c in sig.rows[1].cells:
    clear_cell(c); add_text(c, ' ', size=12)
set_row_height(sig.rows[1], 720)
# names
for c, text in zip(sig.rows[2].cells, ['LILI ASMARNI', 'AMIRUDDIN ARBI']):
    clear_cell(c); add_text(c, text, bold=True, size=12)
set_row_height(sig.rows[2], 360)
# IDs
for c, text in zip(sig.rows[3].cells, ['NIP. -', 'NIP. -']):
    clear_cell(c); add_text(c, text, size=12)
set_row_height(sig.rows[3], 360)
# spacer between blocks
for c in sig.rows[4].cells:
    clear_cell(c); add_text(c, ' ', size=8)
set_row_height(sig.rows[4], 260)

# Second signature grid
sig2 = doc.add_table(rows=4, cols=2)
sig2.alignment = WD_TABLE_ALIGNMENT.CENTER
sig2.autofit = False
for row in sig2.rows:
    for cell in row.cells:
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_width(cell, 7.7)
no_borders(sig2)
for c, text in zip(sig2.rows[0].cells, ['Ketua Program Keahlian', 'Pimpinan Dunia Kerja']):
    clear_cell(c); add_text(c, text, size=12)
set_row_height(sig2.rows[0], 360)
for c in sig2.rows[1].cells:
    clear_cell(c); add_text(c, ' ', size=12)
set_row_height(sig2.rows[1], 720)
for c, text in zip(sig2.rows[2].cells, ['SUPARDI, S.Pd', 'AMIRUDDIN ARBI']):
    clear_cell(c); add_text(c, text, bold=True, size=12)
set_row_height(sig2.rows[2], 360)
for c, text in zip(sig2.rows[3].cells, ['NIP. -', 'NIP. -']):
    clear_cell(c); add_text(c, text, size=12)
set_row_height(sig2.rows[3], 360)

# Bottom coordinator block — centered on the page (date through NIP).
sp = doc.add_paragraph(); sp.paragraph_format.space_after = Pt(0); sp.paragraph_format.space_before = Pt(10)
coord = doc.add_table(rows=5, cols=1)
coord.alignment = WD_TABLE_ALIGNMENT.CENTER
coord.autofit = False
for row in coord.rows:
    for cell in row.cells:
        set_cell_width(cell, 8.0)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
no_borders(coord)

coord_lines = [
    ('Banda Aceh, 27 November 2026', False),
    ('Koordinator PKL', False),
    (' ', False),
    ('Aditia Dharma, S.Pd., M.Pd.', True),
    ('NIP. 197702162006041001', False),
]
for i, (text, bold) in enumerate(coord_lines):
    cell = coord.cell(i, 0)
    clear_cell(cell)
    add_text(cell, text, bold=bold, size=12, align=WD_ALIGN_PARAGRAPH.CENTER)
set_row_height(coord.rows[2], 720)

# Keep table spacing compact and ensure no accidental borders.
for table in doc.tables:
    table.rows[0].cells[0].paragraphs[0].paragraph_format.keep_with_next = True

doc.save(OUT)
print(OUT)
