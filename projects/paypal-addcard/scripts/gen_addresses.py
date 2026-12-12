"""Generator wordlist alamat Indonesia: >=1000 baris, 25+ provinsi, 60+ kota.

Jalankan sekali: python scripts/gen_addresses.py
"""

from __future__ import annotations

import json
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "addresses_id.jsonl"
TARGET = 1200

STREETS = [
    "Jl. Merdeka", "Jl. Sudirman", "Jl. Diponegoro", "Jl. Gatot Subroto", "Jl. Ahmad Yani",
    "Jl. Pahlawan", "Jl. Kartini", "Jl. Melati", "Jl. Mawar", "Jl. Kenanga", "Jl. Anggrek",
    "Jl. Cempaka", "Jl. Flamboyan", "Jl. Dahlia", "Jl. Teratai", "Jl. Kamboja", "Jl. Seroja",
    "Jl. Raya Bogor", "Jl. Raya Solo", "Jl. Raya Malang", "Jl. Raya Semarang", "Jl. Raya Bandung",
    "Jl. Pemuda", "Jl. Veteran", "Jl. Cendrawasih", "Jl. Rajawali", "Jl. Elang", "Jl. Garuda",
    "Jl. Kutilang", "Jl. Perintis Kemerdekaan", "Jl. Cut Nyak Dien", "Jl. Imam Bonjol",
    "Jl. Teuku Umar", "Jl. Pattimura", "Jl. Sisingamangaraja", "Jl. Suprapto", "Jl. Hasanuddin",
    "Jl. Wahidin", "Jl. Juanda", "Jl. Asia Afrika", "Jl. Braga", "Jl. Malioboro", "Jl. Thamrin",
    "Jl. Hayam Wuruk", "Jl. Gajah Mada", "Jl. Majapahit", "Jl. Sriwijaya", "Jl. Airlangga",
    "Jl. Kertajaya", "Jl. Dharmawangsa", "Jl. Bung Tomo", "Jl. Mayjend Sungkono",
    "Jl. Letjen Suprapto", "Jl. Kolonel Sugiono", "Jl. Brigjen Katamso", "Jl. Kapten Tendean",
    "Gg. Mangga", "Gg. Rambutan", "Gg. Durian", "Gg. Salak", "Gg. Jeruk", "Gg. Pisang",
    "Perum Griya Asri", "Perum Bumi Indah", "Perum Taman Sari", "Komplek Pondok Indah",
]

# (kota, provinsi, prefix kode pos)
PLACES = [
    ("Jakarta Pusat", "DKI Jakarta", "101"), ("Jakarta Selatan", "DKI Jakarta", "121"),
    ("Jakarta Barat", "DKI Jakarta", "114"), ("Jakarta Timur", "DKI Jakarta", "134"),
    ("Jakarta Utara", "DKI Jakarta", "141"),
    ("Bandung", "Jawa Barat", "401"), ("Bekasi", "Jawa Barat", "171"), ("Bogor", "Jawa Barat", "161"),
    ("Depok", "Jawa Barat", "164"), ("Cimahi", "Jawa Barat", "405"), ("Sukabumi", "Jawa Barat", "431"),
    ("Tasikmalaya", "Jawa Barat", "461"), ("Cirebon", "Jawa Barat", "451"), ("Garut", "Jawa Barat", "441"),
    ("Semarang", "Jawa Tengah", "501"), ("Surakarta", "Jawa Tengah", "571"), ("Magelang", "Jawa Tengah", "561"),
    ("Salatiga", "Jawa Tengah", "507"), ("Pekalongan", "Jawa Tengah", "511"), ("Tegal", "Jawa Tengah", "521"),
    ("Kudus", "Jawa Tengah", "593"), ("Purwokerto", "Jawa Tengah", "531"),
    ("Surabaya", "Jawa Timur", "601"), ("Malang", "Jawa Timur", "651"), ("Kediri", "Jawa Timur", "641"),
    ("Madiun", "Jawa Timur", "631"), ("Blitar", "Jawa Timur", "661"), ("Mojokerto", "Jawa Timur", "613"),
    ("Pasuruan", "Jawa Timur", "671"), ("Probolinggo", "Jawa Timur", "672"), ("Jember", "Jawa Timur", "681"),
    ("Banyuwangi", "Jawa Timur", "684"), ("Sidoarjo", "Jawa Timur", "612"),
    ("Serang", "Banten", "421"), ("Tangerang", "Banten", "151"), ("Cilegon", "Banten", "424"),
    ("Tangerang Selatan", "Banten", "153"), ("Pandeglang", "Banten", "422"),
    ("Denpasar", "Bali", "801"), ("Singaraja", "Bali", "811"), ("Gianyar", "Bali", "805"),
    ("Mataram", "Nusa Tenggara Barat", "831"), ("Bima", "Nusa Tenggara Barat", "841"),
    ("Kupang", "Nusa Tenggara Timur", "851"), ("Maumere", "Nusa Tenggara Timur", "861"),
    ("Medan", "Sumatera Utara", "201"), ("Binjai", "Sumatera Utara", "207"), ("Pematang Siantar", "Sumatera Utara", "211"),
    ("Tebing Tinggi", "Sumatera Utara", "206"), ("Sibolga", "Sumatera Utara", "225"),
    ("Padang", "Sumatera Barat", "251"), ("Bukittinggi", "Sumatera Barat", "261"), ("Payakumbuh", "Sumatera Barat", "262"),
    ("Pekanbaru", "Riau", "281"), ("Dumai", "Riau", "288"), ("Batam", "Kepulauan Riau", "294"),
    ("Tanjung Pinang", "Kepulauan Riau", "291"),
    ("Jambi", "Jambi", "361"), ("Palembang", "Sumatera Selatan", "301"), ("Lubuklinggau", "Sumatera Selatan", "316"),
    ("Prabumulih", "Sumatera Selatan", "311"), ("Bengkulu", "Bengkulu", "381"),
    ("Bandar Lampung", "Lampung", "351"), ("Metro", "Lampung", "341"),
    ("Pangkal Pinang", "Kepulauan Bangka Belitung", "331"), ("Tanjung Pandan", "Kepulauan Bangka Belitung", "334"),
    ("Pontianak", "Kalimantan Barat", "781"), ("Singkawang", "Kalimantan Barat", "791"),
    ("Banjarmasin", "Kalimantan Selatan", "701"), ("Banjarbaru", "Kalimantan Selatan", "707"),
    ("Palangkaraya", "Kalimantan Tengah", "731"), ("Sampit", "Kalimantan Tengah", "743"),
    ("Samarinda", "Kalimantan Timur", "751"), ("Balikpapan", "Kalimantan Timur", "761"), ("Bontang", "Kalimantan Timur", "753"),
    ("Tanjung Selor", "Kalimantan Utara", "772"), ("Tarakan", "Kalimantan Utara", "771"),
    ("Makassar", "Sulawesi Selatan", "901"), ("Parepare", "Sulawesi Selatan", "911"), ("Palopo", "Sulawesi Selatan", "919"),
    ("Palu", "Sulawesi Tengah", "941"), ("Poso", "Sulawesi Tengah", "946"),
    ("Kendari", "Sulawesi Tenggara", "931"), ("Baubau", "Sulawesi Tenggara", "937"),
    ("Manado", "Sulawesi Utara", "951"), ("Bitung", "Sulawesi Utara", "955"), ("Tomohon", "Sulawesi Utara", "954"),
    ("Gorontalo", "Gorontalo", "961"), ("Mamuju", "Sulawesi Barat", "915"),
    ("Ambon", "Maluku", "971"), ("Tual", "Maluku", "976"), ("Ternate", "Maluku Utara", "977"),
    ("Tidore", "Maluku Utara", "978"),
    ("Jayapura", "Papua", "991"), ("Merauke", "Papua", "996"), ("Timika", "Papua Tengah", "999"),
    ("Sorong", "Papua Barat Daya", "984"), ("Manokwari", "Papua Barat", "983"),
    ("Aceh", "Aceh", "231"), ("Lhokseumawe", "Aceh", "243"), ("Langsa", "Aceh", "244"),
    ("Sabang", "Aceh", "235"),
    ("Yogyakarta", "DI Yogyakarta", "551"), ("Sleman", "DI Yogyakarta", "555"), ("Bantul", "DI Yogyakarta", "557"),
]


def make_row() -> dict:
    city, province, prefix = random.choice(PLACES)
    street = random.choice(STREETS)
    number = random.randint(1, 320)
    rt = random.randint(1, 12)
    rw = random.randint(1, 14)
    zip_code = prefix + str(random.randint(0, 99)).zfill(2)
    return {
        "address1": f"{street} No. {number} RT {rt:02d}/RW {rw:02d}",
        "city": city,
        "state": province,
        "zip": zip_code,
        "country": "ID",
    }


def main() -> int:
    random.seed(20261212)
    rows: list[dict] = []
    seen: set[str] = set()
    guard = 0
    while len(rows) < TARGET and guard < TARGET * 40:
        guard += 1
        row = make_row()
        key = "|".join(row.values())
        if key in seen:
            continue
        seen.add(key)
        rows.append(row)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")

    provinces = {r["state"] for r in rows}
    cities = {r["city"] for r in rows}
    print(f"baris: {len(rows)}")
    print(f"provinsi: {len(provinces)} | kota: {len(cities)}")
    print(f"output: {OUT}")
    return 0 if len(rows) >= 1000 and len(provinces) >= 25 and len(cities) >= 60 else 1


if __name__ == "__main__":
    raise SystemExit(main())
