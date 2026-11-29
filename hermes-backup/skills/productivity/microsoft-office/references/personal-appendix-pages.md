# Biodata / appendix pages with a personal photo

For "buatkan biodata penulis", author-profile appendices, and any page that pairs a
portrait with a short narrative. The page is short but layout failures are obvious,
so build it deliberately instead of letting Word wrap text round an image.

## Two layouts — pick by whether Yang Mulia supplied a template

**Preferred: clone the template he sent.** If he forwards a `Lampiran N - Biodata
Penulis.docx` (or any appendix page whose layout he says is the example), that file
*is* the accepted design. Reproduce it and swap only the photo and the text — do not
rebuild the layout from scratch in a fresh document. The template's floating anchor
lets the narrative flow beside the portrait *and* under it at full text width, which
is what makes the page read as tidy. Rebuilding it as a 1x2 table silently loses
that.

**Fallback: build it yourself** only when no template exists. Use a borderless 1x2
table (photo left, narrative right, widths summing to the text block) and keep the
photo at least 45 mm wide, because the narrative column then shrinks — see the
justification pitfall below.

## Pitfall: a narrow justified column shreds word spacing

Justifying formal Indonesian prose inside a column narrower than ~100 mm stretches
inter-word gaps until the paragraph looks gappy, especially in the last lines before
a sentence break — Indonesian formal text is long-word heavy and gives Word little
room to rebalance. This is the single most common "kurang rapi / terlalu banyak
spasi" complaint on these pages. Mechanism: justification distributes slack across
few word gaps when the measure is short, and a photo column steals exactly that
measure. Fix by giving the text the full 140 mm block and letting it flow under the
photo (template anchor, see below), or by leaving the narrative left-aligned in a
table layout. Never answer the complaint by only nudging line spacing.

## Cloning a template page: what actually has to change

A `.docx` is a zip. The verified sequence is extract → replace → repack:

```python
with zipfile.ZipFile(src, 'r') as z:
    z.extractall(work)                      # work/word/media/image1.jpeg is the portrait
Image.open(user_photo).convert('RGB').save(work / 'word' / 'media' / 'image1.jpeg',
                                           'JPEG', quality=95)
```

Then edit `word/document.xml` (see the element notes below), and repack every file
with `zipfile.ZIP_DEFLATED`, writing `arcname = path.relative_to(work)` so the
package root stays flat. Validate with `docx_validate.py` **and** render the PDF —
package validity does not prove the page looks right.

`scripts/appendix_biodata_from_template.py` does this end to end; prefer running it
over hand-writing the surgery.

### The floating-photo elements

The template portrait lives inside `<wp:anchor>` with `<wp:wrapSquare
wrapText="bothSides"/>`, positioned `relativeFrom="column"` and
top-offset from the paragraph. That configuration is what produces "text beside the
photo, then full width beneath it" — keep it.

- `<wp:extent cx="…" cy="…"/>` and the duplicate `<a:ext cx="…" cy="…"/>` inside
  `<pic:spPr>` are **both** in EMU, and both must be replaced together or Word
  clips/mis-scales the image.
- 1 mm = 36000 EMU. A 62 mm wide portrait therefore needs `cx="2232000"`.
  Compute `cy = cx_mm / aspect` from the real pixel dimensions, never a guess —
  a 3:4 source at 62 mm wide is 82.67 mm tall ⇒ `cy="2976000"`.
- `distL`/`distR` (114300 ≈ 3.2 mm) are the gutter between photo and wrapped text.
  Leave them unless text is kissing the photo.
- The template's own portrait is often only ~61 x 71 mm. Yang Mulia reads that as
  "fotonya terlalu kecil"; enlarge to roughly 62–65 mm wide when he supplies a fresh
  photo, and keep his real aspect ratio.

### Replacing the narrative runs

Locate the run holding the old name (bold) and the following plain runs, then swap
the whole tail of that paragraph in one shot rather than hunting each fragment —
Word splits dictated text into many runs:

```python
pattern = r'(<w:drawing>.*?</w:drawing></w:r>)(.*?)(</w:p>)'
m = re.search(pattern, xml, re.DOTALL)
xml = xml[:m.start(2)] + new_runs + xml[m.end(2):]
```

Keep the identical `rPr` the template used (Times New Roman, `sz 24`, `b` only on the
name run) so the replacement is indistinguishable from the original. Strip the old
author's name, school list, and PKL placement entirely — a leftover `PT. …` line in a
forwarded template is the classic tell that the page was never rewritten.

## Content rules for Yang Mulia Nahlul

- One compact paragraph, roughly the height of the portrait — flowing under the photo
  by a line or two is fine, running half a page is padding he rejects.
- Expand his dictated facts into formal Indonesian prose but keep every fact he gave:
  place of birth including kecamatan/gampong, exact birth date, each school in order,
  department, and what he studied. Drop nothing, invent nothing (no hobbies, awards,
  or addresses he did not state).
- Third person, past tense for school history, no honorifics inside the narrative.
- Use the photo he sends; never reuse the portrait embedded in a forwarded template.
- Keep the `Lampiran N` marker in the page header/top-left exactly as the template
  places it — do not add a second one in the body.

## Verify before shipping

`soffice --headless --convert-to pdf`, then `pdftoppm -png -r 110` and read the PNG
with `vision_analyze`, checking: photo not stretched, text edges even with no gaping
word spacing, text wrapping beside *and* below the photo, and no large dead white
block at the bottom of the page. `docx_validate.py` only proves the package is
well-formed.
