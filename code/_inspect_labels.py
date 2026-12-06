# -*- coding: utf-8 -*-
"""Inspect peds_labels_15mer.csv + row2peptide mapping to design labels.npz."""
import csv, os

BASE = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata"
LAB = os.path.join(BASE, "peds_labels_15mer.csv")
FEAT = os.path.join(BASE, "peds_features_15mer.csv")
R2P = r"C:/EpiPrev/data/processed/row2peptide.tsv"
OUT = r"C:/EpiPrev/logs/labels_inspect.txt"

lines = []
def p(s):
    lines.append(s)
    print(s)

with open(LAB, encoding="utf-8") as f:
    lab = [r for r in csv.reader(f)]
p("LAB header: %s" % lab[0])
p("LAB n_rows(data)=%d" % (len(lab) - 1))
p("LAB first 2 rows:")
for r in lab[1:3]:
    p("   id=%r cols=%d values=%r" % (r[0], len(r), r[1:6]))

with open(FEAT, encoding="utf-8") as f:
    feat = [r for r in csv.reader(f)]
p("FEAT header: %s" % feat[0])
p("FEAT n_rows(data)=%d" % (len(feat) - 1))
p("FEAT first row id=%r cols=%d" % (feat[1][0], len(feat[1])))

if os.path.exists(R2P):
    with open(R2P, encoding="utf-8") as f:
        r2p = [ln.strip().split("\t") for ln in f if ln.strip()]
    p("row2peptide rows=%d head=%r" % (len(r2p), r2p[:2]))
else:
    p("row2peptide MISSING at %s" % R2P)

# id format sample
feat_ids = [r[0] for r in feat[1:] if r]
lab_ids = [r[0] for r in lab[1:] if r]
p("FEAT first id=%r  LAB first id=%r  ids_align=%s" % (feat_ids[0], lab_ids[0], feat_ids == lab_ids))

open(OUT, "w", encoding="utf-8").write("\n".join(lines))
