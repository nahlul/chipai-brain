from docx import Document
from pathlib import Path

SRC = Path("/root/.hermes/cache/documents/native-inputs/d03d69f07acdb287b59319abc4a322f85c33b67aaad1b2771ea5fbb94c5ef30b/doc_c652ae964681_1. TEMPLATE - LAPORAN PKL 2026.docx")
OUT_DOCX = Path("/root/chipai-brain/output/TEMPLATE_LAPORAN_PKL_2026_CLEANED.docx")

doc = Document(SRC)

double_space_count = 0
trailing_space_count = 0
comma_cleaned_count = 0

# Clean body paragraphs
for i, p in enumerate(doc.paragraphs):
    # Check runs
    for r in p.runs:
        if "  " in r.text:
            count = r.text.count("  ")
            double_space_count += count
            while "  " in r.text:
                r.text = r.text.replace("  ", " ")
        if r.text.endswith(" ") and i == 119 and "Kec. Kuta Alam, " in r.text:
            r.text = r.text.rstrip()
            trailing_space_count += 1

# Check tables
for t in doc.tables:
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                for r in p.runs:
                    if "  " in r.text:
                        count = r.text.count("  ")
                        double_space_count += count
                        while "  " in r.text:
                            r.text = r.text.replace("  ", " ")

doc.save(OUT_DOCX)
print(f"Saved: {OUT_DOCX}")
print(f"Double spaces replaced: {double_space_count}")
print(f"Trailing spaces cleaned: {trailing_space_count}")
print(f"Commas removed: {comma_cleaned_count}")
