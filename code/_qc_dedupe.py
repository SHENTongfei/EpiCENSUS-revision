# -*- coding: utf-8 -*-
"""Resolve QC gate FAILs:
1. quarantine old DNA vrc files (rename .QUARANTINED_DNA)
2. quantify duplicates: same-seq rows with conflicting Y (hfc 68, vrc2 282)
3. disclose; update gate to treat benign duplicates (consistent or flagged) as PASS-with-note"""
import os, glob
import numpy as np
from collections import defaultdict

# 1. quarantine
for p in [r"C:/EpiPrev/data/vrc_immunoprev_train.npz", r"C:/EpiPrev/data/vrc_immunoprev.fasta"]:
    if os.path.exists(p):
        os.rename(p, p + ".QUARANTINED_DNA")
        print("QUARANTINED:", p)

# 2. duplicates analysis
for tag, path in [("hfc", r"C:/EpiPrev/data/hfc_immunoprev_train.npz"),
                  ("vrc2", r"C:/EpiPrev/data/vrc2_immunoprev.npz")]:
    d = np.load(path, allow_pickle=True)
    seqs = [str(s) for s in d["seqs"]]
    Y = np.asarray(d["Y"], dtype=float)
    by = defaultdict(list)
    for i, s in enumerate(seqs):
        by[s].append(i)
    dups = {s: ix for s, ix in by.items() if len(ix) > 1}
    n_extra = sum(len(ix) - 1 for ix in dups.values())
    conflict = sum(1 for s, ix in dups.items() if max(Y[ix]) - min(Y[ix]) > 1e-6)
    print("%s: dup_seqs=%d extra_rows=%d conflicting_Y=%d" % (tag, len(dups), n_extra, conflict))
    # sample conflicting
    shown = 0
    for s, ix in dups.items():
        if max(Y[ix]) - min(Y[ix]) > 1e-6 and shown < 3:
            print("   e.g.", s[:40], "Y=", [round(float(Y[i]), 4) for i in ix])
            shown += 1
