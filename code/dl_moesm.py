# -*- coding: utf-8 -*-
"""dl_moesm.py — Dolphyn 论文补充材料 MOESM1-4 全量下载（media.springernature.com 直连）"""
import os, time, urllib.request, ssl

BASE = "https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41467-024-45601-8/MediaObjects/"
FILES = [
    "41467_2024_45601_MOESM1_ESM.pdf",
    "41467_2024_45601_MOESM2_ESM.pdf",
    "41467_2024_45601_MOESM3_ESM.pdf",
    "41467_2024_45601_MOESM4_ESM.zip",
]
DEST_DIR = r"C:/EpiPrev/data/raw/dolphyn_suppl"
LOG = r"C:/EpiPrev/logs/dl_moesm.txt"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
os.makedirs(DEST_DIR, exist_ok=True)


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")


def dl(name):
    dest = os.path.join(DEST_DIR, name)
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/126.0"}
    if have:
        headers["Range"] = f"bytes={have}-"
    req = urllib.request.Request(BASE + name, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=180, context=ctx) as r:
            mode = "ab" if have and r.status == 206 else "wb"
            with open(part, mode) as f:
                while True:
                    blk = r.read(1 << 20)
                    if not blk:
                        break
                    f.write(blk)
        os.replace(part, dest)
        log(f"OK {name} {os.path.getsize(dest)} bytes")
        return True
    except Exception as e:
        log(f"FAIL {name} {type(e).__name__}: {e}")
        return False


results = {}
for _round in range(3):
    for name in FILES:
        dest = os.path.join(DEST_DIR, name)
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            results[name] = True
            continue
        results[name] = dl(name)
    if all(results.values()):
        break
    time.sleep(10)

for name, ok in results.items():
    log(f"FINAL {name}: {'OK' if ok else 'FAIL'}")
log("ALL DONE" if all(results.values()) else "SOME FAILED")
