# -*- coding: utf-8 -*-
"""Retry Zenodo parent records (7979556/7979557) via python+proxy for PEDS annotation file."""
import os, json, urllib.request

os.environ["HTTP_PROXY"] = "http://127.0.0.1:1099"
os.environ["HTTPS_PROXY"] = "http://127.0.0.1:1099"

for rec in ["7979557", "7979556"]:
    url = "https://zenodo.org/api/records/%s" % rec
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=40) as r:
            data = json.loads(r.read().decode("utf-8"))
        print("REC", rec, "OK title:", data.get("metadata", {}).get("title", "?"))
        for f in data.get("files", []):
            print("   file:", f.get("key"), f.get("size"), f.get("links", {}).get("self"))
        json.dump(data, open(r"C:/EpiPrev/logs/zenodo_%s.json" % rec, "w"))
    except Exception as e:
        print("REC", rec, "FAIL:", type(e).__name__, str(e)[:200])
