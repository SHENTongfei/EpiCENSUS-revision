# -*- coding: utf-8 -*-
"""nature_2023_page.py — 抓 s41467-023-37378-z（SISCAPA/MyImmunity 来源论文）Data availability"""
import re, ssl, urllib.request

URL = "https://www.nature.com/articles/s41467-023-37378-z"
OUT = r"C:/EpiPrev/logs/nature_2023_page.txt"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(URL, headers={
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
})
try:
    with urllib.request.urlopen(req, timeout=90, context=ctx) as r:
        html = r.read().decode("utf-8", "ignore")
    lines = [f"html {len(html)} bytes"]
    for pat in (r'osf\.io/[A-Za-z0-9]+', r'zenodo\.org/[A-Za-z0-9./]+', r'github\.com/[A-Za-z0-9_./-]+',
                r'doi\.org/10\.5281/[A-Za-z0-9.]+', r'datadryad\.org/[A-Za-z0-9./]+', r'figshare\.com/[A-Za-z0-9./_-]+'):
        for m in sorted(set(re.findall(pat, html)))[:30]:
            lines.append("LINK: " + m[:200])
    idx = html.find("Data availability")
    if idx >= 0:
        seg = re.sub(r"<[^>]+>", " ", html[idx:idx+4000])
        seg = re.sub(r"\s+", " ", seg)
        lines.append("DATA-AVAIL: " + seg[:2500])
    idx2 = html.find("Code availability")
    if idx2 >= 0:
        seg = re.sub(r"<[^>]+>", " ", html[idx2:idx2+2000])
        seg = re.sub(r"\s+", " ", seg)
        lines.append("CODE-AVAIL: " + seg[:1200])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("OK")
except Exception as e:
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(f"FAIL {type(e).__name__}: {e}\n")
    print(f"FAIL {type(e).__name__}: {e}")
