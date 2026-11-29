"""Perbaiki URL gambar lama yang tersimpan dengan host localhost."""
from pymongo import MongoClient

PUBLIC_BACKEND = "http://104.64.215.247:8001"
OLD_PREFIXES = ("http://localhost:8001", "http://127.0.0.1:8001")

client = MongoClient("mongodb://127.0.0.1:27017")
db = client["trans_koetaradja"]

total = 0
for coll in ("news", "gallery"):
    fixed = 0
    for doc in db[coll].find({"image_url": {"$exists": True}}):
        url = doc.get("image_url") or ""
        if not url.startswith(OLD_PREFIXES):
            continue
        new_url = url
        for prefix in OLD_PREFIXES:
            if new_url.startswith(prefix):
                new_url = PUBLIC_BACKEND + new_url[len(prefix):]
                break
        db[coll].update_one({"_id": doc["_id"]}, {"$set": {"image_url": new_url}})
        fixed += 1
    print(f"{coll}: {fixed} URL diperbaiki")
    total += fixed

print(f"TOTAL: {total}")