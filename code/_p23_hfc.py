# -*- coding: utf-8 -*-
"""P2+P3: build hfc immunoprevalence labels (Y = fraction of 439 samples with
reactivity>0) + sequences; run Ridge/linear baseline precheck on composition
features (red-card gate: if R2>0.9 task too trivial). Save train npz."""
import os, csv
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold
from scipy.stats import spearmanr

HFC = r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv"
OUT_NPZ = r"C:/EpiPrev/data/hfc_immunoprev_train.npz"
AA = "ACDEFGHIKLMNPQRSTVWY"

seqs, Y = [], []
with open(HFC, encoding="utf-8", errors="replace") as f:
    rdr = csv.reader(f)
    hdr = next(rdr)
    n_sample = len(hdr) - 1
    for row in rdr:
        if not row: continue
        rid = row[0]
        seq = rid.split("_")[-1]
        vals = np.array([float(x) for x in row[1:]])
        frac = float((vals > 0).mean())  # immunoprevalence = fraction reactive
        seqs.append(seq); Y.append(frac)
Y = np.array(Y); seqs = np.array(seqs)
print("n=%d  seq_len_min=%d max=%d  Y range=%.3f-%.3f mean=%.3f" %
      (len(seqs), min(map(len, seqs)), max(map(len, seqs)), Y.min(), Y.max(), Y.mean()))

# composition features for ridge precheck
def comp(seqs):
    X = np.zeros((len(seqs), 20))
    for i, s in enumerate(seqs):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
    return X / np.clip(X.sum(1, keepdims=True), 1e-9, None)
Xc = comp(seqs)
# also add dipeptide? keep simple: 20-composition + length
L = np.array([len(s) for s in seqs], float).reshape(-1,1)
X = np.concatenate([Xc, L/50.0], 1)

# Ridge 5-fold CV on composition
kf = KFold(5, shuffle=True, random_state=0)
rhos, r2s = [], []
for tr, te in kf.split(X):
    m = Ridge(alpha=1.0).fit(X[tr], Y[tr])
    p = m.predict(X[te])
    r2s.append(1 - ((Y[te]-p)**2).sum()/max(((Y[te]-Y[te].mean())**2).sum(),1e-9))
    rhos.append(spearmanr(Y[te], p)[0])
print("Ridge(composition) CV: R2=%.4f  Spearman rho=%.4f" % (np.mean(r2s), np.mean(rhos)))
print("RED-CARD GATE: %s (R2<0.9 => DL has space)" % ("PASS=task non-trivial" if np.mean(r2s) < 0.9 else "RED-CARD task trivial"))

np.savez(OUT_NPZ, seqs=seqs, Y=Y.astype(np.float32))
print("saved train npz", OUT_NPZ)
open(r"C:/EpiPrev/logs/hfc_p3.txt","w").write("n=%d Ymean=%.3f ridge_r2=%.4f rho=%.4f\n" % (len(Y), Y.mean(), np.mean(r2s), np.mean(rhos)))