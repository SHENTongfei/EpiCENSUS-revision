# -*- coding: utf-8 -*-
"""MHCFlurry on corrected VRC2 (true viral peptides), 9-mer windows x 3 supertypes."""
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
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from scipy.stats import spearmanr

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
b_t = B[ti]; y_t = Y[ti]; p = best[ti]
auc = float(roc_auc_score(b_t, p))
ths = np.quantile(p, np.linspace(0.15, 0.85, 15))
mcc = float(max(matthews_corrcoef(b_t, (p >= t).astype(int)) for t in ths))
rho = float(spearmanr(y_t, p)[0])
print("MHCFlurry_VRC2: AUROC=%.4f MCC=%.4f rho=%.4f" % (auc, mcc, rho))
json.dump({"MHCFlurry_vrc2": {"AUROC": auc, "MCC": mcc, "rho": rho}},
          open(r"C:/EpiPrev/results/baseline_mhcflurry_vrc2.json", "w"), indent=1)
print("WROTE baseline_mhcflurry_vrc2.json (%.1f min)" % ((time.time()-t0)/60))
