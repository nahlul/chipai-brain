"""Uji ekstraksi kode OTP. Jalankan: .venv/bin/python _test_extract.py"""
from tempmail import extract_code, strip_html

CASES: list[tuple[str, str, str, str, str | None]] = [
    # (nama, subject, html, text, harapan)
    (
        "plain: your verification code is",
        "Verify your email",
        "",
        "Hi. Your verification code is 847291. It expires in 10 minutes.",
        "847291",
    ),
    (
        "kode dipisah spasi",
        "Verify",
        "",
        "Your verification code is\n847 291\nEnter it to continue.",
        "847291",
    ),
    (
        "CSS noise font-weight, kode asli 123456",
        "Your code",
        "<html><head><style>.btn{font-weight:600;font-size:14px;color:#ffffff}"
        ".x{margin:0 20px 30px}</style></head>"
        "<body><p>Your verification code is</p><p style='font-size:24px'>123456</p>"
        "<p>Expires in 10 minutes.</p></body></html>",
        "",
        "123456",
    ),
    (
        "CSS noise + tahun di style",
        "Code",
        "<style>@media (max-width:2026px){.a{width:9999px}}</style>"
        "<div>Your verification code is <b>482913</b></div>",
        "",
        "482913",
    ),
    (
        "Google: kode di depan label",
        "G-482913 is your Google verification code",
        "",
        "G-482913 is your Google verification code.",
        "482913",
    ),
    (
        "Instagram: code is 482913",
        "New login",
        "",
        "Your Instagram code is 482913. Don't share this code with anyone.",
        "482913",
    ),
    (
        "kode verifikasi Anda adalah",
        "Verifikasi",
        "",
        "Halo. Kode verifikasi Anda adalah 4829. Jangan bagikan kode ini.",
        "4829",
    ),
    (
        "Kode OTP: 6 digit",
        "OTP",
        "",
        "Kode OTP: 928471\nBerlaku 5 menit.",
        "928471",
    ),
    (
        "one-time passcode ABC-123",
        "Passcode",
        "",
        "Your one-time passcode is ABC-123. Use it within 5 minutes.",
        "ABC-123",
    ),
    (
        "tanggal sebelum kode",
        "Verify",
        "",
        "2026-12-13 10:00:00\nYour verification code is 847291",
        "847291",
    ),
    (
        "nomor referensi panjang tidak boleh menang",
        "Verify",
        "",
        "Your verification code is 552014. Order reference 202612131234567. "
        "Ticket #99887766554433.",
        "552014",
    ),
    (
        "label di p, kode di p lain",
        "Verify",
        "<p>Your verification code is</p><p><b>774411</b></p>",
        "",
        "774411",
    ),
    (
        "label dua kali, ambil yang pertama",
        "Verify",
        "",
        "Your verification code is 111222. Your reset code is 999888.",
        "111222",
    ),
    (
        "kode di baris sendiri tanpa label",
        "Login",
        "",
        "Halo,\n\nGunakan kode berikut:\n\n482913\n\nTerima kasih.",
        "482913",
    ),
    (
        "preheader tersembunyi display:none",
        "Verify",
        "<div style='display:none'>Preheader 2026 special 99999</div>"
        "<p>Your verification code is <strong>314159</strong></p>",
        "",
        "314159",
    ),
    (
        "script dengan angka",
        "Verify",
        "<script>var v=20261213;track(887766);</script>"
        "<p>Your verification code is 271828</p>",
        "",
        "271828",
    ),
    (
        "Shopee gaya Indonesia",
        "Kode Verifikasi Shopee",
        "",
        "Kode verifikasi Shopee kamu adalah 482913. Kode ini berlaku 10 menit.",
        "482913",
    ),
    (
        "dua kode berbeda, yang menempel label menang",
        "Verify",
        "",
        "Ref 7766. Your verification code is 112233. Code expires 10 min.",
        "112233",
    ),
    (
        "Microsoft: security code",
        "Security code",
        "",
        "Please use the following security code for the Microsoft account. "
        "Security code: 739201",
        "739201",
    ),
    (
        "tanpa kode sama sekali",
        "Newsletter",
        "",
        "Halo, ini promo mingguan untuk kamu. Diskon 20% s.d. 30%.",
        None,
    ),
]


def main() -> None:
    ok = fail = 0
    for name, subject, html, text, want in CASES:
        got = extract_code(subject, text or "", html or "")
        status = "OK  " if got == want else "FAIL"
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[{status}] {name}\n        harap={want!r} dapat={got!r}")
        if got == want:
            print(f"[{status}] {name} -> {got}")
    print(f"\n{ok} lulus, {fail} gagal dari {len(CASES)} kasus")

    # sanity: strip_html membuang CSS
    css = "<style>.a{font-weight:600}</style><p>kode 1234</p>"
    assert "600" not in strip_html(css), strip_html(css)
    print("strip_html: CSS terbuang OK")


if __name__ == "__main__":
    main()
