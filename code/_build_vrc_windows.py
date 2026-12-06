# -*- coding: utf-8 -*-
"""Build VRC 15-mer window fasta (all windows of each 50-mer)."""
import csv
VRC_CSV = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/VRC_reactivity_validation.csv"
WF = r"C:/EpiPrev/data/external/vrc7k/vrc7k_windows15.fasta"
rows = list(csv.DictReader(open(VRC_CSV, encoding="utf-8")))
W = 15
n = 0
with open(WF, "w", encoding="utf-8") as f:
    for pi, r in enumerate(rows):
        p = r["u_pep_id"].split("_", 2)[-1]
        for s in range(len(p) - W + 1):
            f.write(">w%d_%d\n%s\n" % (n, pi, p[s:s+W]))
            n += 1
print("windows=%d written to %s" % (n, WF))