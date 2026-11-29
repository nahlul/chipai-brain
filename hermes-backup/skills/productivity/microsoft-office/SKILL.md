---
name: microsoft-office
description: Create, read, and edit Word, PowerPoint, and Excel files.
version: 2.0.0
author: Nous Research
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [office, word, docx, powerpoint, pptx, excel, xlsx, csv, documents, slides, spreadsheets]
    category: productivity
    related_skills: [pdf]
---

# Microsoft Office Skill

Create, read, edit, and template Word (`.docx`), PowerPoint (`.pptx`), and
Excel (`.xlsx`, `.csv`) files offline with small Python CLIs built on
python-docx, python-pptx, and openpyxl. Office itself is never needed. It does
not open legacy binary formats (`.doc`, `.ppt`, `.xls`) and does not render
pages without LibreOffice.

## When to Use

Pick the format, then read its reference with `skill_view` before working:

| File | Reference | Typical asks |
| --- | --- | --- |
| `.docx` | `references/word.md` | reports, letters, contracts, `{{token}}` templates, tracked changes, comments |
| `.pptx` | `references/powerpoint.md` | pitch decks, brand-template decks, chart refreshes, speaker notes, slide PNGs |
| `.xlsx`, `.csv` | `references/excel.md` | styled multi-sheet workbooks, formulas, charts, CSV conversion, row/column restructures |

Deeper notes: `references/revisions-and-comments.md` (Word review markup),
`references/long-paginated-reports.md` (two-pass pagination, stable contents lists,
and rendered report QA), `references/personal-appendix-pages.md` (biodata/appendix
pages with the user's own photo), and `references/restructuring.md` (Excel
reference shifting). `scripts/appendix_biodata_from_template.py` clones a supplied
biodata template and swaps in the photo and narrative.

- Not for `.doc`/`.ppt`/`.xls`: convert first with
  `soffice --headless --convert-to docx|pptx|xlsx old-file` when LibreOffice is installed.
- Not for `.odt`/`.odp`/`.ods`, or WYSIWYG layout work.

## Prerequisites

- Python 3.10+ with `python-docx`, `python-pptx`, and `openpyxl` (import names
  `docx`, `pptx`, `openpyxl`).
- Pick the interpreter with `terminal`. Use `python` when it already imports
  the libraries (the Hermes Docker image ships them). Otherwise, when `hermes`
  is on PATH, let Hermes build its shared, pinned documents environment under
  the Hermes home: it survives container restarts, never touches the Hermes
  install itself, and is safe to run from several agents at once. When it is
  not (the terminal runs in a Docker sandbox, which has no Hermes), the block
  builds a venv in the sandbox home with the same pinned versions. Use this
  exact block in every document skill so they all share one environment:

  ```bash
  python -c "import docx, pptx, openpyxl" 2>/dev/null && PY=python || if command -v hermes >/dev/null 2>&1; then
    PY="$(hermes pm environment documents --extra documents --extra documents-pdf)"
  else
    PY="$HOME/.cache/hermes-docs-venv/bin/python"
    "$PY" -c "import docx, openpyxl, pptx, reportlab, pypdf, pdfplumber, pypdfium2" 2>/dev/null || (
      # Safe to run from several agents at once: each caller builds a private venv,
      # a symlink publishes the first finished one atomically, the others delete theirs;
      # a published build is replaced and deleted only while it still fails to import.
      mkdir -p "$HOME/.cache" && cd "$HOME/.cache" && stage="$(mktemp -d hermes-docs-venv.XXXXXX)" || exit 1
      old="$(readlink hermes-docs-venv)"  # the published build, if any (another agent may have just published it)
      python3 -m venv "$stage" &&
        "$stage/bin/python" -m pip install -q --disable-pip-version-check python-docx==1.2.0 openpyxl==3.1.5 python-pptx==1.0.2 reportlab==5.1.0 pypdf==6.21.4 pdfplumber==0.11.10 pypdfium2==5.14.0 &&
        "$stage/bin/python" -c "import docx, openpyxl, pptx, reportlab, pypdf, pdfplumber, pypdfium2" &&
        if [ -z "$old" ]; then python3 -c 'import os, sys; os.symlink(*sys.argv[1:])' "$stage" hermes-docs-venv
        elif [ "$(readlink hermes-docs-venv)" = "$old" ] && ! "$old/bin/python" -c "import docx, openpyxl, pptx, reportlab, pypdf, pdfplumber, pypdfium2" 2>/dev/null; then
          ln -s "$stage" "$stage.lnk" && python3 -c 'import os, sys; os.replace(*sys.argv[1:])' "$stage.lnk" hermes-docs-venv &&
            case "$old" in hermes-docs-venv.??????) rm -rf "$old" ;; esac
        fi 2>/dev/null
      [ "$(readlink hermes-docs-venv)" = "$stage" ] || rm -rf "$stage" "$stage.lnk"
    )
  fi
  export PY
  "$PY" scripts/docx_create.py --help
  ```

  Run every helper with `"$PY"`. In PowerShell (Hermes runs on that host, so
  it is on PATH):
  `$env:PY = hermes pm environment documents --extra documents --extra documents-pdf`.
  Never `pip install` into the interpreter that runs Hermes or into the
  `hermes pm environment` one; Hermes owns both.
- Optional: LibreOffice (`soffice`) for PDF export, Excel recalculation, and
  slide rendering, plus poppler (`pdftoppm` or `pdftocairo`) for slide PNGs.
  The helpers that need them report what is missing and exit 0.

## How to Run

Every helper lives in `scripts/`, is an argparse CLI with `--help`, prints
JSON to stdout, and exits non-zero on failure. Run them with `terminal` from
the skill directory. Author JSON specs with `write_file`; read results with
`read_file` or straight from stdout.

```bash
"$PY" scripts/docx_create.py spec.json out.docx
"$PY" scripts/pptx_create.py deck.json out.pptx
"$PY" scripts/xlsx_create.py spec.json report.xlsx
```

## Quick Reference

| Task | Word | PowerPoint | Excel |
| --- | --- | --- | --- |
| Create from JSON spec | `docx_create.py` | `pptx_create.py` | `xlsx_create.py`, `csv_to_xlsx.py` |
| Read back | `docx_read.py --text/--structure` | `pptx_read.py --outline` | `xlsx_read.py --sheets/--json` |
| Edit | `docx_edit.py` | `pptx_edit.py` | `xlsx_edit.py`, `xlsx_restructure.py` |
| Fill a template | `docx_template.py` | `pptx_from_template.py` | — |
| Review / check | `docx_revisions.py`, `docx_comments.py`, `docx_validate.py` | `pptx_render.py` (slide PNGs) | `xlsx_recalc.py`, `xlsx_to_csv.py` |

The per-format reference has the full flag table.

## Procedure

1. Identify the format from the file extension or the ask, and load its
   reference (`skill_view` with `file_path=references/<format>.md`).
2. Set `PY` with the Prerequisites block once per session.
3. Create, edit, or read with that format's helpers; pass an output path to
   keep the original whenever the helper supports one.
4. Verify the result as the reference's Verification section says, then give
   the user the exact output path.

### Approval and signature pages

For institutional approval/signature pages, use borderless fixed-width tables rather than tabs, repeated spaces, or manually positioned text. Build each signatory band as a separate two-column table with equal cell widths, an explicit vertical gap for the signature, and centered text, so left and right signatories stay aligned after Yang Mulia edits the file. When a block is described as belonging "in the middle", give it its own single-column table centered on the page instead of the right-hand cell of a two-column table — a centered two-column table still places text visually right of the page centre.

Procedure:
1. Transcribe the supplied names, roles, dates, NISN/NIP/NIK values, and institution names exactly. Never invent an identifier; if the source gives no NIP for a signatory, write `NIP. -` so every column keeps the same number of lines and baselines stay level.
2. Set A4 page size and Times New Roman, then build the upper and lower signatory bands as borderless two-column tables and any centred block as its own one-column table.
3. Regenerate the DOCX from the generator script, then `docx_read.py`, `docx_validate.py`, LibreOffice PDF conversion, `pdftoppm`, and finally `vision_analyze` on the PNG.
4. Treat the render check as mandatory: confirm one page, no clipped text, aligned column baselines, and that the centred block really sits on the page centre.

Pitfalls:
- A docx that validates is not a laid-out page. `docx_validate.py` proves only the package is intact; alignment has to be seen in the rendered PDF.
- Fix layout in the generator, not in the rendered PDF or by nudging single runs — the next regeneration silently undoes run-level nudges.
- Do not add titles, extra IDs, or signature labels beyond what Yang Mulia supplied. A signed institutional page is challenged on invented data.
- Do not assume right alignment from a screenshot. Reference images are for content; the requested alignment comes from Yang Mulia's words, which override the picture.

### Formal-report quality gate for Yang Mulia Nahlul

For academic or institutional reports, default to a compact but readable body:
Times New Roman 12 pt, justified text, first-line indentation, about 1.5 line
spacing, and zero or very small paragraph spacing. Keep headings close to their
content without crowding it. When Yang Mulia Nahlul will add photographs, leave
clearly captioned, consistently sized placeholders rather than substituting
unverified images. Never call a paginated report final until its table of
contents, list of tables, and list of figures have been checked against the
final rendered PDF. For long reports, follow
`references/long-paginated-reports.md` and provide the editable DOCX plus a PDF
preview when layout review is expected.

- Placeholder scope: never blank out institutional names the template already
  supplies — replacing a principal or program-head name with `(____________)`
  forces Yang Mulia to re-enter data that was already correct. Keep those names
  bolded the same way across sibling signature cells; gradient bold (role and
  NIP bold in one cell, plain in the next) reads as sloppy on a signed page.
- Personal identity comes from Yang Mulia, never from a document he forwards.
  A template or sample appendix carries the previous author's name, birth date,
  schools, and photo; treating those as the report's author plants someone
  else's identity in a signed document. When he supplies his own name/deed
  details and a fresh photo, that supersedes every earlier guess and the name
  constant must be updated everywhere at once (cover, approval page, preface
  signature, metadata) — a partial rename is worse than none. Until he states
  it, leave a labelled placeholder.
- Access-control and workflow tables must be derived from the actual code — grep
  the router decorators (`@router.get|post|put|delete`) and the auth guards — not
  from imagination. Do not list a role as a system user unless a login path
  exists for it; a supervisor who merely reviews output is an evaluation party,
  not an application role. Overstating roles is the fastest way to have a report
  challenged in a defence session.
- When Yang Mulia asks for table content rather than a regenerated file, answer
  with chat-ready markdown tables plus a note on report numbering. Represent
  access rights as a compact matrix, not one prose description per actor: rows
  are concrete actions (login/logout, view/add/edit/delete news, upload/delete
  photos, view/add/edit/delete routes and stops, search features, site settings),
  columns are roles (`Pengunjung`, `Admin`), and cells contain `✓`/`✗`. Group
  rows by subject and put the symbol legend plus the admin-inherits-public-rights
  note under the table. For workflow tables, keep `No. | Tahap | Proses | Hasil`.
- For a user-supplied cleanup prompt, inspect the document before changing it.
  Count double spaces, trailing whitespace, malformed comma sequences, tabs used
  as layout leaders, and commas before `dan`/`serta` separately. Remove genuine
  duplicates and trailing whitespace, but retain commas required by Indonesian
  list grammar, honorifics, addresses, and introductory clauses; do not turn a
  blanket regex into a grammatical rewrite. Preserve intentional tab stops and
  only normalize repeated spaces when they are actual text, then re-read the
  full output and report counts by category.

## Converting to PDF

When LibreOffice is installed, convert headlessly:

```bash
soffice --headless --convert-to pdf --outdir out/ file.docx   # also .pptx, .xlsx
soffice --headless --convert-to csv --outdir out/ report.xlsx # first sheet only
```

Check first with `command -v soffice || command -v libreoffice`. Fonts not on
the host are substituted, so render-check decks before shipping. There is no
pure-Python path to PDF for any of these formats: if `soffice` is missing, say
so rather than approximating. For other sheets use
`xlsx_to_csv.py --sheet NAME`.

## Pitfalls

- **Never blanket-substitute text in the XML.** These files are zip packages, and a
  naive string replace across `document.xml` corrupts them. Edit through the helpers
  (or the python-docx API) and use `patch`/`write_file` only for JSON inputs. The one
  sanctioned exception is cloning a layout Word made: extract, surgically rewrite a
  known element or run tail, repack every part, then run `docx_validate.py` **and**
  render the PDF — see `references/personal-appendix-pages.md`.
- **A judged page is not verified by a valid package.** `docx_validate.py` only proves
  the zip and relationships are intact. Anything Yang Mulia will look at (photos,
  signatures, tables) needs `soffice` → `pdftoppm` → `vision_analyze` before shipping.
- **Text is split into runs.** Word and PowerPoint fragment text at edit
  boundaries; the replace helpers merge equal-format runs first, but a match
  across differently formatted runs takes the first run's formatting.
- **Nothing computes fields or formulas.** Word TOC/page fields and Excel
  formulas are filled in by the office app on open (or by `xlsx_recalc.py`).
- **Encoding.** Write specs as UTF-8; the helpers read UTF-8 explicitly.
- Format-specific traps are in each reference.

## Verification

- Re-read every output with the format's read helper and check the expected
  content is there and the old content is gone.
- Word: `docx_validate.py out.docx` exits 0 after revision, comment, or field
  surgery.
- PowerPoint: render with `pptx_render.py` and check each PNG with
  `vision_analyze` when the render tools exist.
- Excel: `xlsx_read.py --formulas` lists written formulas; run
  `xlsx_recalc.py` when cached values matter.
- The bundled tests are the full contract:
  `"$PY" -m pytest tests/ -q` (needs pytest in that interpreter).
