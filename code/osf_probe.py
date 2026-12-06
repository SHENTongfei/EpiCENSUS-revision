# -*- coding: utf-8 -*-
"""osf_probe.py — 探 OSF 6ht43 文件树结构"""
import json, time, ssl, urllib.request

OUT = r"C:/EpiPrev/logs/osf_probe.txt"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = {"User-Agent": "Mozilla/5.0 Chrome/126.0"}

lines = []
url = "https://api.osf.io/v2/nodes/6ht43/files/osfstorage/?page[size]=100"
try:
    for page in range(5):
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=90, context=ctx) as r:
            data = json.loads(r.read().decode())
        items = data.get("data", [])
        lines.append(f"page {page}: {len(items)} items, total links next={bool(data.get('links',{}).get('next'))}")
        for it in items:
            a = it.get("attributes", {})
            kind = a.get("kind")
            lines.append(f"  {kind} | {a.get('name')} | size={a.get('size')} | {it.get('links',{}).get('download','')[:120]}")
        url = data.get("links", {}).get("next")
        if not url:
            break
except Exception as e:
    lines.append(f"FAIL {type(e).__name__}: {e}")

with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(str(x) for x in lines))
print("done")
