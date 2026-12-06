# -*- coding: utf-8 -*-
"""Diagnose: relation between our vrc npz seqs and validation_peptides.tsv pep_aa,
and where the 40 PEDS wildtypes actually live."""
import csv
import numpy as np

d = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)
npz_seqs = [str(s).upper() for s in d["seqs"]]
print("npz rows:", len(npz_seqs), "unique:", len(set(npz_seqs)))

fh = open(r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/validation_peptides.tsv", encoding="utf-8", errors="replace")
rdr = csv.reader(fh, delimiter="\t")
hdr = next(rdr)
ci = {n: i for i, n in enumerate(hdr)}
tsv = []
for rr in rdr:
    tsv.append((rr[ci["pep_aa"]].upper(), rr))
tsv_seqs = set(t[0] for t in tsv)
print("tsv rows:", len(tsv), "unique:", len(tsv_seqs))

inter_npz_tsv = set(npz_seqs) & tsv_seqs
print("npz & tsv exact:", len(inter_npz_tsv))

# PEDS
peds_var = set(); wt = {}
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    if len(parts) >= 3:
        s = parts[2].upper()
        peds_var.add(s)
        if parts[1] == "wildtype":
            wt.setdefault(parts[0], s)

print("wt(536) in npz:", sum(1 for s in wt.values() if s in set(npz_seqs)))
print("wt in tsv:", sum(1 for s in wt.values() if s in tsv_seqs))
print("peds variants in npz:", len(set(npz_seqs) & peds_var))
print("npz seq length range:", min(map(len, npz_seqs)), max(map(len, npz_seqs)))
print("tsv pep length range:", min(len(s) for s in tsv_seqs), max(len(s) for s in tsv_seqs))
print("npz sample:", npz_seqs[0][:60])
print("tsv sample:", list(tsv_seqs)[0][:60])
