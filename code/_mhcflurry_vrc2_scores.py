# -*- coding: utf-8 -*-
"""MHCFlurry on vrc2: dump per-sample scores (npz) for figure curves.
Identical protocol to _mhcflurry_vrc2.py; additionally saves full-length best scores."""
import mhcgnomes
if not hasattr(mhcgnomes, "Class2Pair"):
    mhcgnomes.Class2Pair = mhcgnomes.Pair
import json, time, warnings
import numpy as np
warnings.filterwarnings("ignore")
t0 = time.time()
from mhcflurry import Class1PresentationPredictor
predictor = Class1PresentationPredictor.load(models_dir=r"C:/EpiPrev/baselines_repo/mhf_pres/models")
ALLELES = ["HLA-A*02:01", "HLA-A*03:01", "HLA-B*07:02"]
K = 9
CHUNK = 200000
from sklearn.metrics import roc_auc_score

import csv as _csv
with open(r"C:/EpiPrev/data/vrc2_for_mhf.csv", encoding="utf-8") as _f:
    _r = _csv.reader(_f); next(_r)
    seqs, Y = [], []
    for row in _r:
        seqs.append(row[0]); Y.append(float(row[1]))
Y = np.array(Y, dtype=np.float32)
B = (Y >= 0.01).astype(int)

wins, owner = [], []
for i, s in enumerate(seqs):
    for j in range(0, max(len(s)-K+1, 1)):
        w = s[j:j+K]
        if len(w) == K:
            wins.append(w); owner.append(i)
owner = np.array(owner)
print("windows=%d" % len(wins), flush=True)
best = np.full(len(seqs), -np.inf, dtype=np.float32)
for al in ALLELES:
    preds = []
    for c in range(0, len(wins), CHUNK):
        df = predictor.predict(wins[c:c+CHUNK], [al], verbose=0)
        preds.append(df["presentation_score"].values.astype(np.float32))
    p = np.concatenate(preds)
    best_al = np.full(len(seqs), -np.inf, dtype=np.float32)
    np.maximum.at(best_al, owner, p)
    best = np.maximum(best, best_al)
    print("  %s done (%.1f min)" % (al, (time.time()-t0)/60), flush=True)

rng = np.random.RandomState(42)
fi = rng.choice(len(Y), int(0.2*len(Y)), replace=False)
ti = np.setdiff1d(np.arange(len(Y)), fi)
auc = float(roc_auc_score(B[ti], best[ti]))
print("MHCFlurry_VRC2 AUROC=%.4f" % auc, flush=True)
np.savez(r"C:/EpiPrev/results/preds/mhcflurry_vrc2_scores.npz", scores=best, ti=ti)
print("SAVED per-sample scores (%.1f min)" % ((time.time()-t0)/60), flush=True)
