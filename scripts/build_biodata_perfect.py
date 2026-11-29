import zipfile
import shutil
from pathlib import Path
from PIL import Image

SRC_DOCX = Path("/root/.hermes/cache/documents/native-inputs/00dfc85abe97f138070939a9fbd4618be71aba8c93fe2e1d254aeef965959367/doc_37a62404b8ed_6. Lampiran 5 - Biodata Penulis.docx")
USER_PHOTO = Path("/root/.hermes/cache/documents/native-inputs/cee0207916ddc2b732331b8a313ee2d7ec02259a7aeda42779b6e31814347fcc/img_527a7985305f.jpg")
OUT_DOCX = Path("/root/chipai-brain/output/Biodata_Penulis_Nahlul_Warsidi.docx")
WORK_DIR = Path("/root/chipai-brain/output/.biodata_rebuild")

if WORK_DIR.exists():
    shutil.rmtree(WORK_DIR)
WORK_DIR.mkdir(parents=True, exist_ok=True)

# 1. Unzip template
with zipfile.ZipFile(SRC_DOCX, 'r') as zin:
    zin.extractall(WORK_DIR)

# 2. Check image in word/media/
media_dir = WORK_DIR / 'word' / 'media'
for f in media_dir.iterdir():
    print(f"Found media: {f.name}")

# Replace image1.jpeg with user photo
# User photo is JPEG, lets convert/save directly to image1.jpeg
im = Image.open(USER_PHOTO)
# Ensure RGB
if im.mode != 'RGB':
    im = im.convert('RGB')
target_img = media_dir / 'image1.jpeg'
im.save(target_img, 'JPEG', quality=95)
print(f"Replaced {target_img} with photo {im.size}")

# 3. Modify word/document.xml
doc_xml_path = WORK_DIR / 'word' / 'document.xml'
with open(doc_xml_path, 'r', encoding='utf-8') as f:
    xml_content = f.read()

# Let's inspect the extent size in xml:
# Currently: cx="2193870" cy="2543175"
# 2193870 EMU = 60.94 mm.
# 2543175 EMU = 70.64 mm.
# User photo ratio is 960x1280 (width:height = 3:4).
# If cx is 60 mm = 2160000 EMU (or 65 mm = 2340000 EMU), cy for 3:4 is:
# Let's make it nicely visible and prominent:
# width = 62 mm -> cx = 62 * 36000 = 2232000 EMU
# height = 62 / 0.75 = 82.67 mm -> cy = 82.6666 * 36000 = 2976000 EMU
old_cx = 'cx="2193870"'
old_cy = 'cy="2543175"'

new_cx = 'cx="2232000"'
new_cy = 'cy="2976000"'

xml_content = xml_content.replace(old_cx, new_cx)
xml_content = xml_content.replace(old_cy, new_cy)

# Let's also check distR and distL (margin around photo wrap)
# Currently: distL="114300" distR="114300" (which is 114300/36000 = 3.175 mm, nice gap!)
# distB="0" distT="0"

# Now let's replace the paragraph content!
# In the template:
# <w:r w:rsidRPr="00E56010"><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>Muhammad Rizqi Ziaulia</w:t></w:r>
# followed by the text runs.

# Let's craft the exact runs:
bio_name = "Nahlul Warsidi"
bio_text = (
    " lahir di Blangpidie, Kecamatan Tangan-Tangan, Gampong Gunung Cut, pada tanggal 1 Februari 2009. "
    "Penulis mengawali pendidikan di SD Negeri 12 Banda Aceh, kemudian melanjutkan ke SMP Negeri 16 Banda Aceh. "
    "Setelah itu, penulis melanjutkan pendidikan ke SMK Negeri 5 Telkom Banda Aceh dengan mengambil jurusan Rekayasa Perangkat Lunak (RPL). "
    "Selama masa studi, penulis mendalami logika dan bahasa pemrograman, pengembangan sistem berbasis web, eksplorasi pemanfaatan teknologi Artificial Intelligence (AI), "
    "serta berbagai teknologi penunjang pengembangan software. Selanjutnya, penulis melaksanakan Praktik Kerja Lapangan (PKL) di Dinas Perhubungan Aceh "
    "dalam pengembangan sistem informasi dan manajemen rute Trans Koetaradja."
)

# In xml, find the paragraph starting with Muhammad Rizqi Ziaulia:
# Let's see what runs exist after <w:drawing>...</w:drawing></w:r>
import re

# Match the drawing run and everything up to the end of the paragraph </w:p>
pattern = r'(<w:drawing>.*?</w:drawing></w:r>)(.*?)(</w:p>)'
match = re.search(pattern, xml_content, re.DOTALL)
if match:
    drawing_part = match.group(1)
    new_runs = (
        f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:b/><w:bCs/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t>{bio_name}</w:t></w:r>'
        f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/><w:sz w:val="24"/><w:szCs w:val="24"/></w:rPr><w:t xml:space="preserve">{bio_text}</w:t></w:r>'
    )
    xml_content = xml_content[:match.start(2)] + new_runs + xml_content[match.end(2):]
    print("Successfully replaced biography text!")
else:
    print("WARNING: Pattern not matched!")

with open(doc_xml_path, 'w', encoding='utf-8') as f:
    f.write(xml_content)

# 4. Repack zip to OUT_DOCX
with zipfile.ZipFile(OUT_DOCX, 'w', zipfile.ZIP_DEFLATED) as zout:
    for file_path in WORK_DIR.rglob('*'):
        if file_path.is_file():
            arcname = file_path.relative_to(WORK_DIR)
            zout.write(file_path, arcname)

print(f"Created {OUT_DOCX}")
