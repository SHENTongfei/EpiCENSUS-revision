# -*- coding: utf-8 -*-
"""Build row-level PLM embedding npz (X per source-row, 3456 rows, with row
ids and y) by slicing the unique-level per-tower mean/meanmax concat via the
row2peptide -> unique-id mapping.
Slices within concat_mean: esm2(0:2560) | esmc(2560:3712) | esm3(3712:5248).
Writes data/row_embeddings/<tower>_{mean,meanmax}.npz (X, ids, y).
"""
import os, csv
import numpy as np

EMB = r"C:/EpiPrev/data/peds_15mer/embeddings/"
R2P = r"C:/EpiPrev/data/processed/row2peptide.tsv"
LAB = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata/peds_labels_15mer.csv"
OUT = r"C:/EpiPrev/data/row_embeddings"
os.makedirs(OUT, exist_ok=True)

emb_ids = [l.strip() for l in open(EMB + "emb_ids.txt", encoding="utf-8") if l.strip()]
id2idx = {uid: k for k, uid in enumerate(emb_ids)}

r2p = {}
with open(R2P, encoding="utf-8") as f:
    next(f)
    for ln in f:
        a = ln.strip().split("\t")
        if len(a) >= 2:
            r2p[a[0]] = a[1]

lab = {}
with open(LAB, encoding="utf-8") as f:
    r = csv.reader(f); next(r)
    for row in r:
        if row and row[0] and row[2].strip():
            lab[row[0]] = int(float(row[2]))

# source row order from labels csv
with open(LAB, encoding="utf-8") as f:
    rr = csv.reader(f); next(rr)
    row_ids = [x[0] for x in rr if x and x[0]]
y = np.array([lab.get(rid, -1) for rid in row_ids], dtype=np.int64)

# unique id -> peptide (peptide = part after the 2nd underscore)
uniq_pep = {}
for uid in emb_ids:
    parts = uid.split("_", 2)
    uniq_pep[parts[2]] = uid

# row -> unique-embedding row index
row2emb = []
missing = 0
for rid in row_ids:
    pep = r2p.get(rid)
    uid = uniq_pep.get(pep) if pep is not None else None
    if uid is None:
        row2emb.append(-1); missing += 1
    else:
        row2emb.append(id2idx[uid])
print("rows=%d missing_emb=%d" % (len(row_ids), missing))
if missing:
    raise SystemExit("unmapped rows present; fix before slicing")

mean = np.asarray(np.load(EMB + "concat_mean.npy", mmap_mode="r"))
mmax = np.asarray(np.load(EMB + "concat_meanmax.npy", mmap_mode="r"))
SPANS = {"esm2": (0, 2560), "esmc": (2560, 3712), "esm3": (3712, 5248)}
for tower, (a, b) in SPANS.items():
    sub = mean[:, a:b][row2emb]
    np.savez(os.path.join(OUT, "%s_mean.npz" % tower), X=sub, ids=np.array(row_ids), y=y)
    mm = mmax[:, a*2:b*2][row2emb]
    np.savez(os.path.join(OUT, "%s_meanmax.npz" % tower), X=mm, ids=np.array(row_ids), y=y)
    print("%s mean=%s mmax=%s" % (tower, sub.shape, mm.shape))
print("DONE ->", OUT)