# -*- coding: utf-8 -*-
"""Build mixed-length PEDS training fasta: peptides from 15/20/25/30/35/40/45
-mer feature tables (strip GGGGS linker, take true peptide). For length-robust
internal training to improve cross-length external transfer."""
import os, csv
import numpy as np

TD = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata"
OUT = r"C:/EpiPrev/data/processed/peds_multilen_unique.fasta"
AA = set("ACDEFGHIKLMNPQRSTVWY")
LENS = [15, 20, 25, 30, 35, 40, 45]

rows = []
for L in LENS:
    fp = os.path.join(TD, "peds_features_%dmer.csv" % L)
    with open(fp, encoding="utf-8") as f:
        fe = [r for r in csv.reader(f)]
    n = 0; bad = 0
    for r in fe[1:]:
        if not r: continue
        rid = r[0]
        part = rid.split("_")[-1]
        # part = GGGGS + real peptide (L); strip GGGGS
        pep = part[5:] if part.startswith("GGGGS") else part
        if len(pep) == L and set(pep) <= AA:
            rows.append((L, rid, pep)); n += 1
        else:
            bad += 1
    print("%d-mer: parsed=%d bad=%d" % (L, n, bad))

# dedupe by peptide (same peptide may appear across lengths? keep first occurrence)
seen = set()
out_rows = []
for L, rid, pep in rows:
    if pep not in seen:
        seen.add(pep); out_rows.append((L, rid, pep))
print("total parsed=%d  unique_peptides=%d" % (len(rows), len(out_rows)))
lens_hist = {}
for L, _, _ in out_rows: lens_hist[L] = lens_hist.get(L, 0) + 1
print("unique per length:", lens_hist)

with open(OUT, "w", encoding="utf-8") as f:
    for i, (L, rid, pep) in enumerate(out_rows):
        f.write(">ml%d_%d_%d\n%s\n" % (L, i, L, pep))
print("WROTE", OUT, "rows", len(out_rows))
open(r"C:/EpiPrev/logs/multilen_fasta.txt", "w", encoding="utf-8").write(
    "unique=%d %s\n" % (len(out_rows), lens_hist))