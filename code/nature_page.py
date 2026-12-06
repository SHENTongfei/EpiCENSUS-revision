# -*- coding: utf-8 -*-
"""nature_page.py — 抓 nature 文章页 HTML，提取 MOESM 链接 + osf.io + zenodo + github"""
import re, ssl, urllib.request

URL = "https://www.nature.com/articles/s41467-024-45601-8"
OUT = r"C:/EpiPrev/logs/nature_page.txt"
HTML = r"C:/EpiPrev/data/raw/nature_s41467-024-45601-8.html"
ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE

req = urllib.request.Request(URL, headers={
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Language": "en-US,en;q=0.9",
})
try:
    with urllib.request.urlopen(req, timeout=90, context=ctx) as r:
        html = r.read().decode("utf-8", "ignore")
    with open(HTML, "w", encoding="utf-8") as f:
        f.write(html)
    lines = []
    # MOESM / supplementary 链接
    for m in sorted(set(re.findall(r'[^"\']*MOESM[^"\']*', html)))[:60]:
        lines.append("MOESM: " + m.strip()[:300])
    for pat in (r'osf\.io/[A-Za-z0-9]+', r'zenodo\.org/[A-Za-z0-9./]+', r'github\.com/[A-Za-z0-9_./-]+'):
        for m in sorted(set(re.findall(pat, html)))[:30]:
            lines.append("LINK: " + m[:200])
    # Data availability 段落
    idx = html.find("Data availability")
    if idx >= 0:
        seg = re.sub(r"<[^>]+>", " ", html[idx:idx+4000])
        seg = re.sub(r"\s+", " ", seg)
        lines.append("DATA-AVAIL: " + seg[:2500])
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(f"html {len(html)} bytes\n" + "\n".join(lines))
    print(f"OK {len(html)} bytes, {len(lines)} hits")
except Exception as e:
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(f"FAIL {type(e).__name__}: {e}\n")
    print(f"FAIL {type(e).__name__}: {e}")
