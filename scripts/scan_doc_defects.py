import re, json
from pathlib import Path
from docx import Document

DOC=Path('/root/.hermes/cache/documents/native-inputs/d03d69f07acdb287b59319abc4a322f85c33b67aaad1b2771ea5fbb94c5ef30b/doc_c652ae964681_1. TEMPLATE - LAPORAN PKL 2026.docx')
doc=Document(DOC)
items=[]
def add(source, p):
    items.append((source, p.text))
for i,p in enumerate(doc.paragraphs): add(f'body[{i}]', p)
for ti,t in enumerate(doc.tables):
    for ri,row in enumerate(t.rows):
        for ci,c in enumerate(row.cells):
            for p in c.paragraphs: add(f'tbl{ti}[{ri},{ci}]', p)
for si,s in enumerate(doc.sections):
    for kind,part in [('hdr',s.header),('ftr',s.footer)]:
        for p in part.paragraphs: add(f'{kind}{si}', p)

checks = {
 'trailing_space': r'\S[ \t]+$',
 'space_before_punct': r'\s+[,.;:!?]',
 'space_after_open_paren': r'\(\s+',
 'space_before_close_paren': r'\s+\)',
 'repeated_dot': r'\.{2,}',
 'repeated_semicolon': r';{2,}',
 'repeated_colon': r':{2,}',
 'comma_comma': r',\s*,',
 'space_after_colon_none': r':[A-Za-z]',
 'tab_in_text': r'\t',
 'double_space': r'  +',
}
for name,pat in checks.items():
    hits=[]
    for src,txt in items:
        for m in re.finditer(pat, txt):
            hits.append({'where':src,'match':m.group(0),'ctx':txt[max(0,m.start()-35):m.end()+35]})
    print(f'\n== {name}: {len(hits)}')
    for h in hits[:25]:
        print(json.dumps(h, ensure_ascii=False))
