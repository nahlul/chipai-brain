"""Probe extractor OTP — pendekatan tabel + diagnosa, bukan assert berderet.

Jalankan: .venv/bin/python _probe.py
Exit 0 hanya bila semua kasus lulus.
"""
import sys

sys.path.insert(0, "/root/chipai-brain/projects/tempmail-bot")
import tempmail as t  # noqa: E402

# (subject, body, html, harapan)
CASES = [
    # --- kasus yang sekarang merah: timestamp sebelum kode ---
    ("", "Your verification code is 2026 12 13 10 00 00 847291", "", "847291"),
    ("", "Your verification code is 2026-12-13T10:00:00.000+07:00 (WIB) 847291", "", "847291"),
    ("", "Your verification code is 000 000 000 847291", "", "847291"),
    ("", "Your verification code is 12 13 2026 847291", "", "847291"),
    ("", "Your verification code is 2026 847291", "", "847291"),
    # --- kontrol: harus tetap hijau ---
    ("", "Your verification code is 10:00 847291", "", "847291"),
    ("", "Your verification code is 2026-12-13 10:00 847291", "", "847291"),
    ("", "Your verification code is 847 291", "", "847291"),
    ("", "Your verification code is 847291", "", "847291"),
    ("", "Your verification code is 847291 2026 12 13 10 00 00 000 000", "", "847291"),
    ("", "Your verification code is: 847291", "", "847291"),
    ("", "YOUR VERIFICATION CODE IS 847291", "", "847291"),
    ("", "Your verification code is 2026-12-13 847291", "", "847291"),
    ("", "Kode verifikasi kamu adalah 847291, berlaku 5 menit", "", "847291"),
    ("", "Your verification code is 847-291", "", "847-291"),
    ("", "Your verification code is 4829", "", "4829"),
    ("", "Kode verifikasi kamu: 482913", "", "482913"),
    ("", "Your verification code is 847291 2026", "", "847291"),
    ("", "Your verification code is 2026", "", "2026"),
    ("", "", "<p>Your verification code is</p><p>847291</p>", "847291"),
    ("", "", "<p>Your verification code is</p><p>847291</p><p>2026</p>", "847291"),
    ("", "", "<p>Your verification code is</p><p><span>847</span><span>291</span></p>", "847291"),
    ("", "", "<p>Your verification code is</p><p>847-291</p>", "847-291"),
    ("", "", "<p>Copyright 2026</p><p>Order 482913</p>", "482913"),
    ("", "", "<p>Order #2026 confirmed</p><p>Your code is 847291</p>", "847291"),
    ("", "", "<p>Your verification code is</p><p>Enter it below</p><p>847291</p>", "847291"),
    ("", "", '<div><span style="font-size:32px">847291</span></div>', "847291"),
    ("", "Order 482913\n\n2026-12-13", "", "482913"),
]


def run() -> int:
    bad = 0
    for i, (subj, body, html, want) in enumerate(CASES, 1):
        got = t.extract_code(subj, body, html)
        ok = got == want
        bad += not ok
        label = (body or html).replace("\n", " ")[:58]
        print(f"{i:02d} {'OK  ' if ok else 'FAIL'} got={got!r:<10} want={want!r:<10} | {label}")
    print(f"\ngagal: {bad}/{len(CASES)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(run())
