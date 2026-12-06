# -*- coding: utf-8 -*-
"""A3 rerun: myimm per-sample baselines -> myimm_baseline_preds.npz"""
import json, time, warnings
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")
t0 = time.time()
R = r"C:/EpiPrev/results"
AA = "ACDEFGHIKLMNPQRSTVWY"
HFC = r"C:/EpiPrev/data/hfc_immunoprev_train.npz"

def comp_seqs(ss):
    X = np.zeros((len(ss), 21))
    for i, s in enumerate(ss):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s)/50
    return X/np.clip(X[:, :20].sum(1, keepdims=True), 1e-9, None)

Yh = np.load(HFC, allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
Xh_c = comp_seqs([str(s) for s in np.load(HFC, allow_pickle=False)["seqs"]])

dm = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)
seqs_m = [str(s) for s in dm["seqs"]]
Ym = dm["Y"].astype(np.float32); Bm = (Ym >= np.quantile(Ym, 0.80)).astype(np.float32)
rng = np.random.RandomState(42)
# original script drew VRC split first from the SAME rng; replicate stream order
n_v = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)["Y"].shape[0]
_ = rng.choice(n_v, int(0.2*n_v), replace=False)
fi_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
ti_m = np.setdiff1d(np.arange(len(Ym)), fi_m)
Xm_c = comp_seqs(seqs_m)
X_r = np.concatenate([Xh_c, Xm_c[fi_m]], 0); y_r = np.concatenate([Bh, Bm[fi_m]], 0)
sc = StandardScaler().fit(X_r); X_r_s = sc.transform(X_r); X_t_s = sc.transform(Xm_c[ti_m])
store = {"b": Bm[ti_m].astype(np.float32), "y": Ym[ti_m]}
for name, mdl in [("Ridge", Ridge(alpha=1.0)), ("LogReg_L2", LogisticRegression(max_iter=2000)),
                  ("RandomForest", RandomForestClassifier(n_estimators=500, random_state=0, n_jobs=12)),
                  ("HistGradBoost", HistGradientBoostingClassifier(random_state=0))]:
    mdl.fit(X_r_s, y_r)
    p = mdl.predict(X_t_s) if name == "Ridge" else mdl.predict_proba(X_t_s)[:, 1]
    auc = roc_auc_score(Bm[ti_m].astype(int), p)
    store[name] = p.astype(np.float32)
    hits = [r0 for r0 in json.load(open(R + "/baselines_sklearn.json"))
            if "myimm" in r0["tag"].lower() and "randomforest" in r0["tag"].lower()] if name == "RandomForest" else []
    print("myimm %-14s AUROC=%.4f %s" % (name, auc,
          ("(published %.4f)" % hits[0]["AUROC"]) if hits else ""), flush=True)
    if hits: assert abs(auc - hits[0]["AUROC"]) < 2e-3
np.savez(R + "/preds/myimm_baseline_preds.npz", **store)
print("A3 SAVED (%.1f min)" % ((time.time()-t0)/60), flush=True)
