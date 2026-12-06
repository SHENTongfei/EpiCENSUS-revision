# -*- coding: utf-8 -*-
"""P2: build immunoprevalence labels from hfc_pubEpitopes (training, Zenodo
10448728). Inspect structure, then per-peptide immunoprevalence Y =
fraction of samples with reactivity. Also ridge precheck (P3) on coming step.
Only touch on-disk data; no downloads."""
import os, csv
import numpy as np

HFC = r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv"
OUT = r"C:/EpiPrev/logs/hfc_immunoprev.txt"

L, last = [], None
with open(HFC, encoding="utf-8", errors="replace") as f:
    rdr = csv.reader(f)
    hdr = next(rdr)
    L.append("hfc header n_cols=%d" % len(hdr))
    L.append("header[:20]=%s" % hdr[:20])
    row = next(rdr); L.append("first row n=%d sample=%s" % (len(row), row[:8]))
    # count
    n = 0
    for _ in rdr: n += 1
    L.append("data rows=%d" % n)
open(OUT, "w", encoding="utf-8").write("\n".join(L))
print("\n".join(L))