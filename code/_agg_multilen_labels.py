# -*- coding: utf-8 -*-
"""Aggregate reactivity_binary labels for mixed-length unique peptides.
For each unique peptide in peds_multilen_unique.fasta, collect labels across
all length tables it appears in; use majority (consistency check)."""
import os, csv
import numpy as np

TD = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata"
FASTA = r"C:/EpiPrev/data/processed/peds_multilen_unique.fasta"
OUT = r"C:/EpiPrev/data/processed/multilen_labels.npy"
OUT_IDS = r"C:/EpiPrev/data/processed/multilen_ids.txt"
AA = set("ACDEFGHIKLMNPQRSTVWY")
LENS = [15, 20, 25, 30, 35, 40, 45]

# peptide -> list of labels across lengths
pep_lab = {}
for L in LENS:
    lp = os.path.join(TD, "peds_labels_%dmer.csv" % L)
    with open(lp, encoding="utf-8") as f:
        la = [r for r in csv.reader(f)]
    for r in la[1:]:
        if not r or not r[0]: continue
        rid = r[0]
        part = rid.split("_")[-1]
        pep = part[5:] if part.startswith("GGGGS") else part
        if len(pep) == L and set(pep) <= AA and len(r) >= 3 and r[2].strip():
            lab = int(float(r[2]))
            pep_lab.setdefault(pep, []).append(lab)

# read fasta in order
ids, peps = [], []
cur = None
for ln in open(FASTA, encoding="utf-8"):
    ln = ln.strip()
    if not ln: continue
    if ln.startswith(">"):
        cur = ln[1:].split()[0]; ids.append(cur)
    else:
        peps.append(ln.upper())

assert len(ids) == len(peps), (len(ids), len(peps))
n_pos, n_missing, n_inconsistent = 0, 0, 0
labels = []
for pep in peps:
    lst = pep_lab.get(pep)
    if lst is None:
        labels.append(-1); n_missing += 1; continue
    if len(set(lst)) > 1: n_inconsistent += 1
    y = 1 if sum(lst) > len(lst)/2 else 0
    labels.append(y); n_pos += y
labels = np.array(labels, dtype=np.int64)
print("unique=%d  pos=%d  pos_rate=%.4f  missing=%d  inconsistent=%d"
      % (len(peps), n_pos, n_pos/max(len(peps),1), n_missing, n_inconsistent))
np.save(OUT, labels)
with open(OUT_IDS, "w", encoding="utf-8") as f:
    f.write("\n".join(ids))
print("WROTE", OUT, OUT_IDS)
open(r"C:/EpiPrev/logs/multilen_labels.txt", "w", encoding="utf-8").write(
    "unique=%d pos=%d rate=%.4f missing=%d inconsistent=%d\n" % (len(peps), n_pos, n_pos/max(len(peps),1), n_missing, n_inconsistent))