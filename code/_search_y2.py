# -*- coding: utf-8 -*-
"""Search all project + memory docs for y2_public reconstruction facts:
14 positive peptide IDs, IEDB-based logic, 0.409% origin."""
import glob, os, re

paths = (glob.glob(r"C:/EpiPrev/*.md") + glob.glob(r"C:/EpiPrev/**/*.md", recursive=True) +
         glob.glob(r"C:/Users/TS/WorkBuddy/2026-09-08-01-41-53/.workbuddy/memory/*.md"))
kws = ["y2_public", "public_epitope", "0.409", "MOESM7", "IEDB", "14 正类", "14正类",
       "epitope_table_export", "epitope", "literature"]
out = []
seen = set()
for f in paths:
    try:
        t = open(f, encoding="utf-8", errors="replace").read()
    except Exception:
        continue
    rel = f.replace("C:/EpiPrev/", "").replace("C:/Users/TS/WorkBuddy/2026-09-08-01-41-53/.workbuddy/memory/", "MEM:")
    for kw in kws:
        for m in re.finditer(re.escape(kw), t, re.I):
            s = max(0, m.start() - 70); e = min(len(t), m.end() + 90)
            snippet = " ".join(t[s:e].split())
            key = (kw, snippet[:60])
            if key in seen:
                continue
            seen.add(key)
            out.append("%s | %s | %s" % (rel, kw, snippet))
            if len(out) >= 80:
                break
        if len(out) >= 80:
            break
    if len(out) >= 80:
        break
open(r"C:/EpiPrev/logs/y2_ledger_search.txt", "w", encoding="utf-8").write("\n".join(out))
print("hits", len(out))
