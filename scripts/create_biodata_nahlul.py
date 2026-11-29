from docx import Document
from docx.shared import Mm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from pathlib import Path

OUT = Path('/root/chipai-brain/output')
PHOTO = Path('/root/.hermes/cache/documents/native-inputs/cee0207916ddc2b732331b8a313ee2d7ec02259a7aeda42779b6e31814347fcc/img_527a7985305f.jpg')
DOCX = OUT / 'Biodata_Penulis_Nahlul_Warsidi.docx'

def font(run, size=12, bold=False, italic=False):
    run.font.name = 'Times New Roman'
    run._element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic

def no_borders(table):
    tblPr = table._tbl.tblPr
    borders = tblPr.first_child_found_in('w:tblBorders')
    if borders is None:
        borders = OxmlElement('w:tblBorders')
        tblPr.append(borders)
    for edge in ('top','left','bottom','right','insideH','insideV'):
        tag = 'w:' + edge
        el = borders.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            borders.append(el)
        el.set(qn('w:val'), 'nil')

def cell_margin(cell, top=0, start=80, bottom=0, end=120):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = tcPr.first_child_found_in('w:tcMar')
    if tcMar is None:
        tcMar = OxmlElement('w:tcMar'); tcPr.append(tcMar)
    for side, value in [('top',top),('start',start),('bottom',bottom),('end',end)]:
        node = tcMar.find(qn('w:'+side))
        if node is None:
            node = OxmlElement('w:'+side); tcMar.append(node)
        node.set(qn('w:w'), str(value)); node.set(qn('w:type'), 'dxa')

def setup_para(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, first=True, after=0, line=1.35):
    pf = p.paragraph_format
    pf.alignment = align
    pf.line_spacing = line
    pf.space_before = Pt(0)
    pf.space_after = Pt(after)
    pf.first_line_indent = Mm(8) if first else Mm(0)

doc = Document()
sec = doc.sections[0]
sec.page_width = Mm(210); sec.page_height = Mm(297)
sec.left_margin = Mm(40); sec.right_margin = Mm(30)
sec.top_margin = Mm(22); sec.bottom_margin = Mm(22)

# Lampiran marker
p = doc.add_paragraph(); setup_para(p, WD_ALIGN_PARAGRAPH.LEFT, False, 0, 1.0)
r = p.add_run('Lampiran 5'); font(r, 12, bold=True, italic=True)

# Title
p = doc.add_paragraph(); setup_para(p, WD_ALIGN_PARAGRAPH.CENTER, False, 4, 1.0)
r = p.add_run('BIODATA PENULIS'); font(r, 12, bold=True)

# Photo + biography, borderless and fixed widths
layout = doc.add_table(rows=1, cols=2)
layout.autofit = False
no_borders(layout)
layout.columns[0].width = Mm(42)
layout.columns[1].width = Mm(98)
left, right = layout.rows[0].cells
left.width = Mm(42); right.width = Mm(98)
for c in (left, right):
    c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
    cell_margin(c)

pp = left.paragraphs[0]
pp.alignment = WD_ALIGN_PARAGRAPH.CENTER
pp.paragraph_format.space_after = Pt(0)
run = pp.add_run()
run.add_picture(str(PHOTO), width=Mm(35), height=Mm(45))

bio = ('Nahlul Warsidi lahir di Blangpidie, Kecamatan Tangan-Tangan, Gampong Gunung Cut, pada tanggal 1 Februari 2009. Ia mengawali pendidikan di SD Negeri 12 Banda Aceh, kemudian melanjutkan pendidikan di SMP Negeri 16 Banda Aceh. Setelah itu, ia melanjutkan pendidikan di SMK Negeri 5 Telkom Banda Aceh pada jurusan Rekayasa Perangkat Lunak (RPL). Selama menempuh pendidikan, ia mempelajari dasar-dasar pemrograman, pengembangan website, pemanfaatan teknologi kecerdasan buatan, serta berbagai teknologi pendukung dalam pengembangan perangkat lunak.')
p = right.paragraphs[0]
setup_para(p, WD_ALIGN_PARAGRAPH.JUSTIFY, True, 0, 1.35)
# Name bold, rest normal
r = p.add_run('Nahlul Warsidi '); font(r, 12, bold=True)
r = p.add_run(bio[len('Nahlul Warsidi '):]); font(r, 12)

# keep a small space below block
p = doc.add_paragraph(); setup_para(p, WD_ALIGN_PARAGRAPH.LEFT, False, 0, 1.0)

# Core properties
doc.core_properties.title = 'Biodata Penulis - Nahlul Warsidi'
doc.core_properties.author = 'Nahlul Warsidi'
doc.core_properties.subject = 'Lampiran 5 Biodata Penulis'
OUT.mkdir(parents=True, exist_ok=True)
doc.save(DOCX)
print(DOCX)
