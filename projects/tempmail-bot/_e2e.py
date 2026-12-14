import asyncio, random, sys; sys.path.insert(0,".")
from tempmail import TempMail, extract_code
async def main():
    api = TempMail()
    doms = await api.domains()
    addr = "nahlulchip@2fa.my.id"
    print("alamat:", addr, "| domain tersedia:", len(doms))
    print("sebelum:", len(await api.list_emails(addr)))
    for i in range(36):
        await asyncio.sleep(5)
        mails = await api.list_emails(addr)
        print(i, len(mails), flush=True)
        if mails:
            m = mails[0]
            full = await api.get_email(m["id"])
            print("SUBJECT:", m.get("subject"))
            print("TEXT:", (full.get("text_content") or "")[:400])
            print("HTML:", (full.get("html_content") or "")[:400])
            print("KODE:", extract_code(full.get("subject",""), full.get("text_content") or "", full.get("html_content") or ""))
            return
    print("tidak ada email masuk dalam 120s")
asyncio.run(main())
