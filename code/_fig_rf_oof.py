# -*- coding: utf-8 -*-
"""RF comp21 grouped OOF for internal figures (fills per-sample gap).
Same protocol as _grouped_fix_and_validation.py section 2."""
import json, time, warnings
import numpy as np
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import GroupKFold
from sklearn.ensemble import RandomForestClassifier
warnings.filterwarnings("ignore")
t0 = time.time()
AA = "ACDEFGHIKLMNPQRSTVWY"
d = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs = [str(s) for s in d["seqs"]]
Y = d["Y"].astype(np.float32)
B = (Y >= np.quantile(Y, 0.80)).astype(np.int64)
prefix = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s: i for i, s in enumerate(sorted(set(prefix.tolist())))}
groups = np.array([seg_ix[p] for p in prefix.tolist()])
X = np.zeros((len(seqs), 21))
for i, s in enumerate(seqs):
    for c in s:
        if c in AA: X[i, AA.index(c)] += 1
    X[i, 20] = len(s) / 50
X = X / np.clip(X[:, :20].sum(1, keepdims=True), 1e-9, None)
gkf = GroupKFold(5)
oof = np.zeros(len(Y))
for tr, te in gkf.split(X, B, groups=groups):
    rf = RandomForestClassifier(n_estimators=500, random_state=0, n_jobs=16).fit(X[tr], B[tr])
    oof[te] = rf.predict_proba(X[te])[:, 1]
auc = float(roc_auc_score(B, oof))
ths = np.quantile(oof, np.linspace(0.15, 0.85, 15))
mcc = float(max(matthews_corrcoef(B, (oof >= t).astype(int)) for t in ths))
print("RF comp21 grouped AUROC=%.4f MCC=%.4f (ref 0.7997)" % (auc, mcc), flush=True)
ref = json.load(open(r"C:/EpiPrev/results/internal_grouped_fix.json"))["grouped_baselines"]["RF_comp21"]
assert abs(auc - ref) < 2e-3
np.savez(r"C:/EpiPrev/results/preds/internal_rf_comp21_oof.npz", oof_rf=oof.astype(np.float32))
print("saved (%.1f min)" % ((time.time() - t0) / 60), flush=True)
