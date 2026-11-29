# Long Paginated Word Reports

Use this workflow for academic reports, internship reports, manuals, and other Word documents whose front matter, body numbering, tables, figures, and table of contents must agree with the final rendered pages.

## Procedure

1. **Inventory the source template before writing.** Run `docx_read.py` separately with `--text`, `--structure`, `--styles`, and `--images DIR`. Record page size, margins, section count, numbering scheme, fonts, paragraph spacing, table shapes, captions, and fixed institutional text. Treat user-supplied identity data as authoritative. Keep unknown personal fields as visible placeholders instead of inventing values; retain template-provided institutional names only when they are not contradicted and flag time-sensitive names for confirmation.

2. **Lock the content model and replacement plan.** List every front-matter title, chapter/subheading, table caption, and figure caption that must appear in the generated document. If the user will add photos later, generate explicit, consistently sized image placeholders with final captions so pagination can be checked before delivery.

3. **Generate with deterministic layout.** Use named units in helper signatures (`width_mm`, `height_cm`) and convert them exactly. Assert that table column widths sum to the usable page width (`page width - left margin - right margin`); Word/LibreOffice auto-fit can hide a unit error while producing different wrapping on another machine. Disable auto-fit when fixed academic layout matters, repeat header rows on multipage tables, and keep rows from splitting when practical.

   When you correct a width helper's unit, audit **every** call site in the same pass before regenerating. Fixing one table at a time surfaces the next bad width only after a full generate-plus-render cycle, and each cycle costs minutes: convert cm→mm callers to the same unit, set each column width through the table's grid as well as its cells, then run the generator once. A silently auto-scaled table is the tell that the numbers were 10× off — 150 mm of columns in a 140 mm text block still renders, just not as authored.

   Repeat the header row (`w:tblHeader`) **and** stop row splitting (`w:cantSplit`) on every body row of a multipage table, otherwise a two-line cell tears across the page boundary and the continuation page looks broken.

   Put forced page starts on the incoming heading:

   ```python
   heading.paragraph_format.page_break_before = True
   ```

   Do not append `doc.add_page_break()` after content that may already end at a page boundary; the explicit break can become an otherwise empty numbered page. The symptom is a numbered page carrying nothing but its page number, which shifts every subsequent contents entry by one.

4. **Use a two-pass pagination loop for manual contents lists.**

   - Generate a draft `.docx` with placeholder page numbers.
   - Convert it with LibreOffice: `soffice --headless --convert-to pdf --outdir work draft.docx`.
   - Read each PDF page with `pdfplumber` and normalize whitespace per line.
   - Find headings and captions by normalized **full-line equality**, not substring search. A substring search can match the same title inside the table of contents and assign the TOC page instead of the actual section page. If a caption wraps, match the normalized text across adjacent lines or shorten the caption consistently.
   - Derive front-matter Roman numbers from physical pages after the unnumbered cover. Derive body numbers from the exact physical page containing the first body chapter.
   - Regenerate the document with resolved numbers, render it again, recompute the map, and require the second map to equal the first. Reject unresolved sentinel values such as `000`.

   A minimal exact-line finder:

   ```python
   def norm(text):
       return " ".join((text or "").split()).casefold()

   def find_heading_page(page_texts, heading, start=0, last=False):
       target = norm(heading)
       hits = []
       for index, text in enumerate(page_texts[start:], start=start + 1):
           lines = {norm(line) for line in (text or "").splitlines()}
           if target in lines:
               hits.append(index)
       return (hits[-1] if last else hits[0]) if hits else None
   ```

5. **Verify structure, content, and rendered appearance.**

   - Run `docx_validate.py`.
   - Re-read with `docx_read.py --text` and `--structure`; assert required identities/titles exist and stale template names/topics do not.
   - Inspect extracted PDF text page by page for accidental blank pages, missing headings, split captions, and numbering discontinuities.
   - Render critical pages with `pdftoppm`: cover, approval/signature page, every contents-list page, the first page of each chapter, every multipage table boundary, and the final appendix page. Check the PNGs visually for clipping, overlap, orphaned captions, imbalanced whitespace, and placeholder sizing.
   - For Indonesian academic conventions, place table captions above tables and figure captions below figures unless the supplied template explicitly requires another style. Ensure the contents lists point to the page where the caption and item begin. Because the caption sits above the table, a table that runs onto a second page still maps to the page where it starts — that is correct, not a mismatch, as long as the header row repeats on the continuation page. Do not "fix" such an entry by chasing the table's last page.

6. **Deliver both review formats when useful.** The editable `.docx` is the primary artifact; include the rendered PDF as a phone-friendly preview when the user is reviewing layout or pagination.

## Layout Rules for Compact Academic Reports

- Keep body text justified with a first-line indent and approximately 1.5 line spacing.
- Use zero or very small paragraph `space_after`; closeness between paragraphs must not collapse line spacing inside a paragraph.
- Keep headings close to the following paragraph while preventing headings from being stranded at the bottom of a page.
- Size photo placeholders for the expected replacement image. Do not leave a final page containing one small placeholder and large unused space unless that page is intentionally reserved for a full-page attachment.
- Do not declare the report final until contents-list numbers match the final rendered PDF, not merely the draft or Word field codes.
