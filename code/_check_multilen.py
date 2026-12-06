# -*- coding: utf-8 -*-
"""Check multi-length PEDS data (15/20/25/30/35/40/45-mer) availability for
length-robust internal training."""
import os, csv, hashlib

TD = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata"
OUT = []
for L in [15, 20, 25, 30, 35, 40, 45]:
    fp = os.path.join(TD, "peds_features_%dmer.csv" % L)
    lp = os.path.join(TD, "peds_labels_%dmer.csv" % L)
    if not (os.path.exists(fp) and os.path.exists(lp)):
        OUT.append("%d-mer: MISSING" % L); continue
    with open(fp, encoding="utf-8") as f:
        fe = [r for r in csv.reader(f)]
    with open(lp, encoding="utf-8") as f:
        la = [r for r in csv.reader(f)]
    feat_n = len(fe) - 1
    hdr = fe[0]
    # sample a peptide from first data row id (last _ token)
    rid0 = fe[1][0]
    last = rid0.split("_")[-1]
    OUT.append("%d-mer: feat=%d rows, labels=%d rows, n_cols=%d, sample_last_token_len=%d, id0=%s"
               % (L, feat_n, len(la)-1, len(hdr), len(last), rid0[:40]))
print("\n".join(OUT))
open(r"C:/EpiPrev/logs/multilen_check.txt", "w", encoding="utf-8").write("\n".join(OUT))