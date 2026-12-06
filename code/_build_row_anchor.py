# -*- coding: utf-8 -*-
"""Build row-level anchor data for plm_cells:
  - data/splits/{test,train_balanced,train_full}.csv  (row_id, reactivity_binary)
  - data/row_features.npz                            (X=handcrafted features, ids, y)
Derived bit-exactly from results/split_locks.json frozen_id_lists + source CSVs.
"""
import os, csv, json
import numpy as np

BASE = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata"
FEAT = os.path.join(BASE, "peds_features_15mer.csv")
LAB = os.path.join(BASE, "peds_labels_15mer.csv")
LOCK = r"C:/EpiPrev/results/split_locks.json"
SPLITS = r"C:/EpiPrev/data/splits"
OUT_FEAT = r"C:/EpiPrev/data/row_features.npz"
LOG = r"C:/EpiPrev/logs/row_anchor_build.txt"

lines = []
def p(s):
    lines.append(s); print(s)

os.makedirs(SPLITS, exist_ok=True)

# 1. features -> X (numeric) + row_ids
with open(FEAT, encoding="utf-8") as f:
    feat = [r for r in csv.reader(f)]
hdr = feat[0]
feat_rows = [r for r in feat[1:] if r]
row_ids = [r[0] for r in feat_rows]
X = np.array([[float(v) for v in r[1:]] for r in feat_rows], dtype=np.float32)
p("features rows=%d cols=%d ids_ok=%s" % (len(feat_rows), X.shape[1], row_ids[0][:12]))
p("feature nan=%d inf=%d" % (int(np.isnan(X).sum()), int(np.isinf(X).sum())))

# 2. labels -> y per row_id
lab = {}
with open(LAB, encoding="utf-8") as f:
    r = csv.reader(f); next(r)
    for row in r:
        if row and row[0] and row[2].strip():
            lab[row[0]] = int(float(row[2]))
y = np.array([lab.get(rid, -1) for rid in row_ids], dtype=np.int64)
p("labels mapped=%d missing=%d pos_rate=%.4f" % (int((y != -1).sum()), int((y == -1).sum()), (y == 1).mean() if (y != -1).any() else -1))

# 3. splits from lock frozen_id_lists
lock = json.load(open(LOCK, encoding="utf-8"))
frozen = lock["frozen_id_lists"]
sets_ = {
    "test": frozen["test_row_ids"],
    "train_balanced": frozen["train_row_ids_balanced"],
    "train_full": frozen["train_row_ids_full"],
}
for name, ids in sets_.items():
    labels = []
    for rid in ids:
        labels.append(lab.get(rid, -1))
    with open(os.path.join(SPLITS, name + ".csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "y"])
        for rid, ly in zip(ids, labels):
            w.writerow([rid, ly])
    p("%s.csv rows=%d pos_rate=%.3f" % (name, len(ids), (np.array(labels) == 1).mean() if labels else -1))

# 4. row features npz (X/ids/y) for plm_cells --feats
np.savez(OUT_FEAT, X=X, ids=np.array(row_ids), y=y)
p("SAVED %s  X=%s ids=%d" % (OUT_FEAT, X.shape, len(row_ids)))
open(LOG, "w", encoding="utf-8").write("\n".join(lines))
print("DONE")