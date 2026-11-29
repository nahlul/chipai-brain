"""Isi teks Template Seminar PKL 2026 untuk Nahlul Warsidi (Trans Koetaradja).

Hanya teks yang diubah; gambar, logo, dan seluruh bentuk grafis tetap utuh.
Formatting run pertama dipertahankan agar warna/ukuran/ketebalan tidak berubah.
"""
from __future__ import annotations

import copy
from pathlib import Path

from pptx import Presentation
from pptx.util import Pt

SRC = Path(
    "/root/.hermes/cache/documents/native-inputs/"
    "b4a87544c9eccd69762db32053af79002af8408a77805713789e5c4ffec6b14f/"
    "doc_efe9851a022a_Template Seminar Laporan PKL dan Project Akhir - 2026.pptx"
)
OUT = Path("/root/chipai-brain/output/Seminar_PKL_2026_Nahlul_Warsidi_Trans_Koetaradja.pptx")


def set_shape_text(shape, text: str) -> None:
    """Ganti teks shape, pertahankan format run pertama."""
    tf = shape.text_frame
    lines = text.split("\n")
    first_para = tf.paragraphs[0]
    template_run = first_para.runs[0] if first_para.runs else None
    if template_run is None:
        tf.text = text
        return

    # buang run tambahan pada paragraf pertama
    for run in first_para.runs[1:]:
        run._r.getparent().remove(run._r)
    first_para.runs[0].text = lines[0]

    # hapus paragraf lain
    for para in list(tf.paragraphs[1:]):
        para._p.getparent().remove(para._p)

    # tambah paragraf baru meniru format paragraf pertama
    for line in lines[1:]:
        new_p = copy.deepcopy(first_para._p)
        first_para._p.getparent().append(new_p)
        from pptx.text.text import _Paragraph

        para = _Paragraph(new_p, tf)
        for run in para.runs[1:]:
            run._r.getparent().remove(run._r)
        para.runs[0].text = line


EDITS: dict[int, dict[int, str]] = {
    # ---- Slide 1: cover ----
    0: {
        5: "PENGEMBANGAN WEBSITE TRANS KOETARADJA",
        6: "NAHLUL WARSIDI",
        7: "NISN 0096093420  •  REKAYASA PERANGKAT LUNAK",
        8: "DINAS PERHUBUNGAN ACEH\n8 JUNI – 31 OKTOBER 2026",
    },
    # ---- Slide 2: profil tempat PKL ----
    1: {
        6: "DINAS PERHUBUNGAN ACEH",
        7: "Pemerintah Aceh",
        10: "Perhubungan darat, laut, dan udara",
        13: "Jl. Mayjen T. Hamzah Bendahara No. 52, Banda Aceh",
        20: "Ditempatkan pada pengembangan website Trans Koetaradja.",
    },
    # ---- Slide 3: ringkasan kegiatan ----
    2: {
        6: "Analisis Kebutuhan",
        7: "Mengidentifikasi kebutuhan informasi masyarakat serta kebutuhan pengelola data rute.",
        10: "Pengembangan Antarmuka",
        11: "Membangun halaman publik dan panel admin dengan React.js dan Tailwind CSS.",
        14: "Pengembangan Backend dan Data",
        15: "Menyediakan API FastAPI, basis data MongoDB, serta data koridor dan halte.",
        16: "Fokus pembelajaran: pengembangan front-end, back-end, pengelolaan data, dan pengujian sistem.",
    },
    # ---- Slide 4: project PKL ----
    3: {
        1: "Project di tempat PKL — Website Trans Koetaradja",
        6: "Menyediakan portal informasi publik dan pengelolaan data rute Trans Koetaradja.",
        8: "Sistem berbasis web",
        9: "Halaman publik dan panel admin berjalan pada satu sistem terpadu.",
        11: "Hak akses pengguna",
        12: "Pengunjung membaca informasi, admin mengelola konten, koridor, dan halte.",
        14: "Alur penggunaan",
        15: "Pengunjung mencari koridor dan halte → admin memperbarui data → data tampil pada halaman publik.",
    },
    # ---- Slide 5: project tambahan / fitur unggulan ----
    4: {
        1: "Project Akhir — Fitur Unggulan Website Trans Koetaradja",
        3: "04 • PROJECT AKHIR",
        5: "Website Trans Koetaradja",
        6: "Dikembangkan selama kegiatan PKL di Dinas Perhubungan Aceh.",
        9: "Memudahkan masyarakat memperoleh informasi rute, halte, dan panduan perjalanan.",
        11: "Fitur utama",
        12: "Penjelajah koridor, pencari halte terdekat, dan perencana perjalanan multi-koridor.",
        14: "Teknologi yang digunakan",
        15: "React.js, Tailwind CSS, FastAPI, MongoDB, Leaflet, OSRM",
        22: "Penjelajah Koridor",
        23: "Perencana Perjalanan",
    },
    # ---- Slide 6: kendala, solusi, simpulan ----
    5: {
        3: "05 • REFLEKSI",
        7: "Sinkronisasi data rute dan urutan halte antara halaman publik dan panel admin",
        9: "Halaman publik memakai data koridor langsung dari API, seed hanya berjalan saat koleksi kosong, dan setiap perubahan diuji ulang.",
        12: "PKL memberi pengalaman menerapkan kompetensi RPL pada pekerjaan nyata.",
        13: "Pengalaman mencakup pengembangan front-end, back-end, pengelolaan basis data, pemetaan digital, pengujian, serta dokumentasi sistem.",
    },
}


def main() -> None:
    prs = Presentation(str(SRC))
    slides = list(prs.slides)

    for slide_idx, mapping in EDITS.items():
        slide = slides[slide_idx]
        shapes = list(slide.shapes)
        for shape_idx, new_text in mapping.items():
            shape = shapes[shape_idx]
            set_shape_text(shape, new_text)

    # Judul slide 1 & 5 lebih panjang: rapatkan sedikit agar tidak menabrak panel kanan
    title_s1 = list(slides[0].shapes)[5]
    for para in title_s1.text_frame.paragraphs:
        for run in para.runs:
            run.font.size = Pt(18)

    for idx in (1, 4):
        title = list(slides[idx].shapes)[1]
        for para in title.text_frame.paragraphs:
            for run in para.runs:
                run.font.size = Pt(24)

    # Judul slide 4 lebih panjang daripada judul template; beri ruang untuk tag kanan.
    title_project = list(slides[3].shapes)[1]
    for para in title_project.text_frame.paragraphs:
        for run in para.runs:
            run.font.size = Pt(24)

    # Nama instansi di kartu slide 2 lebih panjang daripada contoh aslinya
    instansi = list(slides[1].shapes)[6]
    for para in instansi.text_frame.paragraphs:
        for run in para.runs:
            run.font.size = Pt(18)

    prs.save(str(OUT))
    print(f"saved: {OUT}")
    print(f"slides: {len(prs.slides)}")


if __name__ == "__main__":
    main()
