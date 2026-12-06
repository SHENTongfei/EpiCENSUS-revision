# -*- coding: utf-8 -*-
"""PUA L1b: quantify PEDS <-> VRC overlap + extract taxa annotations.
1. exact overlap of 536 wildtypes and 46,070 variants vs 7,226 VRC peptides
2. near-overlap screen (shared 8-mer sketch) for unmatched
3. pull taxa annotations for matched VRC rows from validation_peptides.tsv
4. per-VRC-row identity class -> disjoint VRC subset definition"""
import csv, json, warnings
import numpy as np
warnings.filterwarnings("ignore")

# PEDS wildtypes + variants
wt = {}
variants = set()
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    if len(parts) >= 3:
        s = parts[2].upper()
        variants.add(s)
        if parts[1] == "wildtype":
            wt.setdefault(parts[0], s)
print("PEDS: wildtypes=%d unique seqs=%d" % (len(wt), len(variants)))

# VRC with annotations
vp = {}
fh = open(r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/validation_peptides.tsv", encoding="utf-8", errors="replace")
rdr = csv.reader(fh, delimiter="\t")
hdr = next(rdr)
print("validation_peptides cols:", hdr)
rows = list(rdr)
col = {name: i for i, name in enumerate(hdr)}
vrc = []
for rr in rows:
    pep = rr[col["pep_aa"]].upper() if "pep_aa" in col else rr[5].upper()
    vrc.append((pep, rr))
print("VRC rows:", len(vrc))

# 1. exact overlap
wt_exact = {}
for pep, rr in vrc:
    for pid, s in wt.items():
        if s == pep:
            wt_exact[pid] = rr
var_exact = set()
vrc_exact = []
for pep, rr in vrc:
    if pep in variants:
        vrc_exact.append((pep, rr))
print("EXACT: wildtypes in VRC=%d / %d ; VRC rows that equal a PEDS seq=%d / %d" %
      (len(wt_exact), len(wt), len(vrc_exact), len(vrc)))

# 2. near-overlap: 8-mer sketch
K = 8
def kmers(s): return {s[i:i+K] for i in range(len(s)-K+1)}
var_kmers = {}
for s in variants:
    for k in kmers(s):
        var_kmers.setdefault(k, set()).add(s)   # memory-heavy; instead map kmer->count only
print("sketch built", flush=True)
near = []
for pep, rr in vrc:
    ks = kmers(pep)
    hits = 0
    for k in ks:
        if k in var_kmers:
            hits += 1
            break
    if hits:
        near.append(pep)
print("VRC rows sharing >=1 8-mer with PEDS: %d / %d" % (len(near), len(vrc)))

# 3. annotations for wildtypes matched
anno = {}
for pid, rr in wt_exact.items():
    def g(name, default_i=None):
        if name in col and col[name] < len(rr): return rr[col[name]]
        return rr[default_i] if default_i is not None and default_i < len(rr) else ""
    anno[pid] = {"species": g("species"), "genus": g("genus"), "gene": g("gene"), "acc": g("acc", 4)}
from collections import Counter
c = Counter(v["species"] for v in anno.values())
print("matched wildtype species:", c.most_common(12))

json.dump({"n_wildtypes": len(wt), "n_variants_unique": len(variants), "n_vrc": len(vrc),
           "wildtype_exact_in_vrc": len(wt_exact), "vrc_rows_exact_in_peds": len(vrc_exact),
           "vrc_rows_near_8mer": len(near),
           "wildtype_annotations": anno},
          open(r"C:/EpiPrev/results/peds_vrc_overlap_audit.json", "w"), indent=1)
print("WROTE peds_vrc_overlap_audit.json")
