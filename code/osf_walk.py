# -*- coding: utf-8 -*-
"""osf_walk.py — 递归遍历 OSF 6ht43 文件树，产出 manifest"""
import json, time, ssl, urllib.request

OUT = r"C:/EpiPrev/logs/osf_manifest.json"
LOG = r"C:/EpiPrev/logs/osf_walk.txt"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
UA = {"User-Agent": "Mozilla/5.0 Chrome/126.0"}


def log(m):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {m}\n")


def fetch(url, tries=3):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=120, context=ctx) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            log(f"  fetch retry {i+1} {type(e).__name__}: {e}")
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"fetch failed: {url}")


files = []
folders_done = set()
queue = ["https://api.osf.io/v2/nodes/6ht43/files/osfstorage/?page[size]=100&path=/"]
while queue:
    url = queue.pop(0)
    while url:
        data = fetch(url)
        for it in data.get("data", []):
            a = it.get("attributes", {})
            if a.get("kind") == "folder":
                rel = it.get("relationships", {}).get("files", {}).get("links", {}).get("related", {}).get("href")
                if rel and rel not in folders_done:
                    folders_done.add(rel)
                    queue.append(rel + "?page[size]=100&path=/")
                log(f"folder {a.get('path')} {a.get('name')}")
            else:
                dl = it.get("links", {}).get("download", "")
                files.append({"path": a.get("materialized", a.get("path", "")), "name": a.get("name"),
                              "size": a.get("size"), "download": dl, "guid": a.get("guid")})
        url = data.get("links", {}).get("next")

with open(OUT, "w", encoding="utf-8") as f:
    json.dump(files, f, ensure_ascii=False, indent=1)
total = sum(x["size"] or 0 for x in files)
log(f"DONE files={len(files)} total_bytes={total}")
print("done")
