#!/usr/bin/env python3
"""Clone a supplied biodata/appendix template, swap in the user's photo and text.

Keeps the template's floating anchored portrait (wrapSquare) so the narrative flows
beside and then below the photo at full text width, instead of being squeezed into a
narrow justified column.

Usage:
  python appendix_biodata_from_template.py --template T.docx --photo P.jpg \
      --name "Nahlul Warsidi" --body " lahir di ..." --out OUT.docx [--photo-width-mm 62]

Body is inserted verbatim after the bold name run; keep the leading space.
Prints JSON. Requires python-docx only for validation-friendliness (not imported here),
Pillow for aspect-ratio math and JPEG re-encoding.
"""
import argparse
import json
import re
import shutil
import zipfile
from pathlib import Path

from PIL import Image

EMU_PER_MM = 36000


def replace_photo(work: Path, photo: Path) -> tuple[float, float]:
    media = work / 'word' / 'media'
    targets = sorted(p for p in media.iterdir() if p.is_file()) if media.is_dir() else []
    if not targets:
        raise SystemExit('no media/ files in template: the template has no embedded photo')
    im = Image.open(photo)
    if im.mode != 'RGB':
        im = im.convert('RGB')
    dest = targets[0]                      # template portrait; usually image1.jpeg
    im.save(dest, 'JPEG', quality=95)
    return im.size                        # (w, h) in px for aspect math


def set_extent(xml: str, cx: int, cy: int) -> str:
    """Rewrite every cx/cy pair (wp:extent and a:ext) so Word does not crop."""
    xml = re.sub(r'<wp:extent cx="\d+" cy="\d+"/>',
                 f'<wp:extent cx="{cx}" cy="{cy}"/>', xml, count=1)
    xml = re.sub(r'<a:ext cx="\d+" cy="\d+"/>',
                 f'<a:ext cx="{cx}" cy="{cy}"/>', xml, count=1)
    return xml


def replace_body(xml: str, name: str, body: str) -> str:
    rpr_name = ('<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
                'w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="24"/>'
                '<w:szCs w:val="24"/></w:rPr>')
    rpr_plain = ('<w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" '
                 'w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr>')
    new_runs = (f'<w:r>{rpr_name}<w:t>{name}</w:t></w:r>'
                f'<w:r>{rpr_plain}<w:t xml:space="preserve">{body}</w:t></w:r>')
    m = re.search(r'(<w:drawing>.*?</w:drawing></w:r>)(.*?)(</w:p>)', xml, re.DOTALL)
    if not m:
        raise SystemExit('no anchored drawing followed by runs: template layout differs')
    return xml[:m.start(2)] + new_runs + xml[m.end(2):]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument('--template', required=True)
    ap.add_argument('--photo', required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('--body', required=True, help='text after the bold name; keep leading space')
    ap.add_argument('--out', required=True)
    ap.add_argument('--photo-width-mm', type=float, default=62.0)
    ap.add_argument('--workdir', default=None)
    a = ap.parse_args()

    out = Path(a.out)
    work = Path(a.workdir) if a.workdir else out.parent / ('.' + out.stem + '_work')
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(a.template, 'r') as z:
        z.extractall(work)

    px_w, px_h = replace_photo(work, Path(a.photo))
    cx = round(a.photo_width_mm * EMU_PER_MM)
    cy = round(a.photo_width_mm * (px_h / px_w) * EMU_PER_MM)

    doc_xml = work / 'word' / 'document.xml'
    xml = doc_xml.read_text(encoding='utf-8')
    xml = set_extent(xml, cx, cy)
    xml = replace_body(xml, a.name, a.body)
    doc_xml.write_text(xml, encoding='utf-8')

    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        for p in sorted(work.rglob('*')):
            if p.is_file():
                z.write(p, p.relative_to(work))

    print(json.dumps({
        'out': str(out),
        'photo_px': [px_w, px_h],
        'extent_emu': [cx, cy],
        'size_mm': [round(cx / EMU_PER_MM, 1), round(cy / EMU_PER_MM, 1)],
        'next': 'soffice --headless --convert-to pdf then pdftoppm + vision_analyze',
    }, indent=2))


if __name__ == '__main__':
    main()
