# -*- coding: utf-8 -*-
"""Thorough check of PV2T datasets - look for bridging rate / per-sample reactivity."""
import os, csv
import numpy as np

OSF = r"C:/EpiPrev/data/raw/osf_6ht43"

# candidate PV2T files
files = {
    "PV2Tannotation.csv": "63e0281078a62305dd99dae1",
    "PV2T_meta.tsv": "63e028041e968605d5b25792",
    "PV2T_meta_with_IDs.csv": "63e028282781fc067c00a319",
    "PV2T_meta.tsv2": "63e028521e968605d5b257df",
    "PV2species.csv": "63e028ee1e968605d5b258a8",
}

for name, sid in files.items():
    p = os.path.join(OSF, sid)
    if not os.path.exists(p):
        print("MISSING %s (%s)" % (name, sid)); continue
    # read header
    if name.endswith('.tsv'):
        f = open(p, encoding="utf-8", errors="replace")
        head = [next(f) for _ in range(3)]
    else:
        f = open(p, encoding="utf-8", errors="replace")
        head = [next(f) for _ in range(3)]
    f.close()
    # print header + first data row
    print("=== %s (%dB) ===" % (name, os.path.getsize(p)))
    hdr_cols = head[0].rstrip("\n").split("\t" if name.endswith('.tsv') else ",")
    print("  cols=%d first:%s" % (len(hdr_cols), hdr_cols[:8]))
    print("  row1: %s" % head[1].rstrip("\n")[:200])
    # detect sample columns (bridge rate / reactivity)
    for kw in ["bridge", "rate", "reactive", "prevalence", "count", "IgG", "sample"]:
        hits = [c for c in hdr_cols if kw.lower() in c.lower()]
        if hits:
            print("  [%s] columns: %s" % (kw, hits[:6]))
    print()

# Count rows
print("\n== row counts ==")
for name, sid in files.items():
    p = os.path.join(OSF, sid)
    if not os.path.exists(p): continue
    n_lines = sum(1 for _ in open(p, encoding="utf-8", errors="replace"))
    print("  %-28s rows(data)=%d" % (name, n_lines-1))