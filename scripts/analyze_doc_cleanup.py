import re, json
from pathlib import Path
from docx import Document

DOC=Path('/root/.hermes/cache/documents/native-inputs/d03d69f07acdb287b59319abc4a322f85c33b67aaad1b2771ea5fbb94c5ef30b/doc_c652ae964681_1. TEMPLATE - LAPORAN PKL 2026.docx')
doc=Document(DOC)
items=[]

def add(source, idx, p):
    txt=p.text
    if txt:
        items.append((source,idx,txt))

for i,p in enumerate(doc.paragraphs): add('body',i,p)
for ti,t in enumerate(doc.tables):
    for ri,row in enumerate(t.rows):
        for ci,c in enumerate(row.cells):
            for pi,p in enumerate(c.paragraphs): add(f'table{ti}r{ri}c{ci}',pi,p)
for si,s in enumerate(doc.sections):
    for kind,part in [('header',s.header),('footer',s.footer),('first_header',s.first_page_header),('first_footer',s.first_page_footer),('even_header',s.even_page_header),('even_footer',s.even_page_footer)]:
        for i,p in enumerate(part.paragraphs): add(f'{kind}{si}',i,p)
        for ti,t in enumerate(part.tables):
            for ri,row in enumerate(t.rows):
                for ci,c in enumerate(row.cells):
                    for pi,p in enumerate(c.paragraphs): add(f'{kind}{si}.table{ti}r{ri}c{ci}',pi,p)

patterns={
 'double_spaces': lambda s: re.findall(r' {2,}',s),
 'double_comma': lambda s: re.findall(r',\s*,+',s),
 'comma_before_period': lambda s: re.findall(r',\s*\.',s),
 'comma_at_start': lambda s: re.findall(r'^\s*,+',s),
 'comma_before_and': lambda s: re.findall(r',\s+(?:dan|atau|serta)\b',s,re.I),
}
for name,fn in patterns.items():
    matches=[]
    for source,idx,txt in items:
        ms=fn(txt)
        if ms: matches.append({'source':source,'idx':idx,'text':txt,'matches':ms})
    print('\n###',name,'count',sum(len(x['matches']) for x in matches),'locations',len(matches))
    for x in matches:
        print(json.dumps(x, ensure_ascii=False))
