# -*- coding: utf-8 -*-
"""Dolphyn-RF baseline (the source paper's own model): their exact feature set
(4 scores + 20 AA + 12 DIAMOND + 400 AA-dipeptide + 144 DIAMOND-dipeptide)
+ RandomForest(100) -- under the SAME segment-GroupKFold(5) as our honest protocol."""
import os, csv, json, time, warnings
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from scipy.stats import spearmanr
warnings.filterwarnings("ignore")

t0 = time.time()
AA = ['A','R','N','D','C','Q','E','G','H','I','L','K','M','F','P','S','T','W','Y','V']
DIAMONDS = ['K','C','G','H','I','M','F','Y','W','P','S']
AA_DIAM = {'A':'S','R':'K','N':'K','D':'K','C':'C','Q':'K','E':'K','G':'G','H':'H','I':'I','L':'I','K':'K','M':'M','F':'F','P':'P','S':'S','T':'S','W':'W','Y':'Y','V':'I'}

d = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs = [str(s) for s in d["seqs"]]
Y = d["Y"].astype(np.float32)
B = (Y >= np.quantile(Y, 0.80)).astype(np.int64)
prefix = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s: i for i, s in enumerate(sorted(set(prefix)))}
groups = np.array([seg_ix[p] for p in prefix])

def dolphyn_features(seq):
    f = []
    L = max(len(seq), 1)
    for sc, chars in [("hydro","AILMFWV"),("polar","NQST"),("pos","KRH"),("neg","DE")]:
        f.append(sum(seq.count(c) for c in chars)/L)
    for aa in AA: f.append(seq.count(aa)/L)
    diam = "".join(AA_DIAM[c] for c in seq if c in AA_DIAM)
    for dAA in DIAMONDS: f.append(diam.count(dAA)/max(len(diam),1))
    for a1 in AA:
        for a2 in AA:
            f.append((seq.count(a1+a2))/max(L-1,1))
    for d1 in DIAMONDS:
        for d2 in DIAMONDS:
            f.append((diam.count(d1+d2))/max(len(diam)-1,1))
    return f

print("building Dolphyn features (%d seqs, %d feats)..." % (len(seqs), 4+20+11+400+121), flush=True)
X = np.array([dolphyn_features(s) for s in seqs], dtype=np.float32)
print("features done (%.1f min)" % ((time.time()-t0)/60), flush=True)

gkf = GroupKFold(5)
oof = np.zeros(len(Y))
for tr, te in gkf.split(X, B, groups=groups):
    clf = RandomForestClassifier(n_estimators=100, n_jobs=12, random_state=1).fit(X[tr], B[tr])
    oof[te] = clf.predict_proba(X[te])[:, 1]
auc = float(roc_auc_score(B, oof))
ths = np.quantile(oof, np.linspace(0.15,0.85,15))
mcc = float(max(matthews_corrcoef(B, (oof>=t).astype(int)) for t in ths))
rho = float(spearmanr(Y, oof)[0])
print("Dolphyn-RF (their features+RF, our grouped protocol): AUROC=%.4f MCC=%.4f rho=%.4f" % (auc, mcc, rho))
json.dump({"DolphynRF_grouped": {"AUROC": auc, "MCC": mcc, "rho": rho}},
          open(r"C:/EpiPrev/results/baseline_dolphyn_rf.json","w"), indent=1)
print("WROTE baseline_dolphyn_rf.json (%.1f min)" % ((time.time()-t0)/60))
