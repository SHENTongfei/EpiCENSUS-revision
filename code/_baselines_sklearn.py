# -*- coding: utf-8 -*-
"""Supplementary 'garbage' baseline suite: 8 classical models under the
IDENTICAL protocol as our 6-tower model (same splits, same metrics).
Protocol: train = hfc(all) + ext(20% FT); test = ext(80% held).
Features: amino-acid composition + length (21-dim) - no PLM knowledge.
Metrics: identical full_metrics() as _comprehensive_v2.py."""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")

t0 = time.time()
# --- identical labels/splits as comprehensive_v2 (rng=42) ---
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)
rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

def comp(npz_path):
    d = np.load(npz_path, allow_pickle=False); ss = [str(s) for s in d["seqs"]]
    X = np.zeros((len(ss), 21))
    AA = "ACDEFGHIKLMNPQRSTVWY"
    for i, s in enumerate(ss):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s)/50
    return X/np.clip(X[:, :20].sum(1, keepdims=True), 1e-9, None)

Xh_c = comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
Xv_c = comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_c = comp(r"C:/EpiPrev/data/myimm_sub15k.npz")

def full_metrics(y_bin, y_reg, p, tag):
    m = {"tag": tag}
    m["AUROC"] = float(roc_auc_score(y_bin.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15, 0.85, 15))
    m["MCC"] = max(float(matthews_corrcoef(y_bin.astype(int), (p >= t).astype(int))) for t in ths)
    m["rho"] = float(spearmanr(y_reg, p)[0])
    th_y = np.quantile(y_reg, 0.90); y_top = (y_reg >= th_y).astype(int)
    o = np.argsort(-p)
    k10 = max(int(len(y_reg)*0.10), 1); k20 = max(int(len(y_reg)*0.20), 1)
    m["EF@10"] = float(y_top[o[:k10]].mean()/max(y_top.mean(), 1e-9))
    m["EF@20"] = float(y_top[o[:k20]].mean()/max(y_top.mean(), 1e-9))
    m["Prec@10"] = float(y_top[o[:k10]].mean())
    print("%-34s AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f EF@20=%.2f Prec@10=%.3f"
          % (tag, m["AUROC"], m["MCC"], m["rho"], m["EF@10"], m["EF@20"], m["Prec@10"]))
    return m

def make_models():
    return [
        ("Ridge",            Ridge(alpha=1.0)),
        ("LogReg_L2",        LogisticRegression(max_iter=2000, C=1.0)),
        ("RandomForest",     RandomForestClassifier(n_estimators=500, random_state=0, n_jobs=8)),
        ("SVM_RBF",          SVC(probability=True, random_state=0)),
        ("HistGradBoost",    HistGradientBoostingClassifier(random_state=0)),
        ("KNN_k15",          KNeighborsClassifier(n_neighbors=15)),
        ("MLP_sk_64_32",     MLPClassifier(hidden_layer_sizes=(64,32), max_iter=800, random_state=0)),
        ("GaussianNB",       GaussianNB()),
    ]

results = []
for ext, X_c, B_c, Y_c, fi, ti in [("VRC", Xv_c, Bv, Yv, ft_idx_v, test_idx_v),
                                    ("MyImm", Xm_c, Bm, Ym, ft_idx_m, test_idx_m)]:
    X_r = np.concatenate([Xh_c, X_c[fi]], 0)
    y_r = np.concatenate([Bh, B_c[fi]], 0)
    sc = StandardScaler().fit(X_r); X_r_s = sc.transform(X_r); X_t_s = sc.transform(X_c[ti])
    for name, mdl in make_models():
        if name == "Ridge":
            mdl.fit(X_r_s, y_r); p = mdl.predict(X_t_s)
        else:
            mdl.fit(X_r_s, y_r); p = mdl.predict_proba(X_t_s)[:, 1]
        results.append(full_metrics(B_c[ti], Y_c[ti], p, "%s_%s(comp21)" % (name, ext)))

# --- internal 5-fold for the two strongest classical models (RF, HistGB) ---
from sklearn.model_selection import KFold
kf = KFold(5, shuffle=True, random_state=0)
for name in ["RandomForest", "HistGradBoost"]:
    aucs = []
    for tr, te in kf.split(Xh_c):
        mdl = RandomForestClassifier(n_estimators=500, random_state=0, n_jobs=8) if name == "RandomForest" \
              else HistGradientBoostingClassifier(random_state=0)
        mdl.fit(Xh_c[tr], Bh[tr])
        aucs.append(roc_auc_score(Bh[te].astype(int), mdl.predict_proba(Xh_c[te])[:, 1]))
    print("INTERNAL 5fold %s(comp21): AUROC=%.4f+-%.4f" % (name, np.mean(aucs), np.std(aucs)))
    results.append({"tag": "%s_internal_5fold(comp21)" % name, "AUROC": float(np.mean(aucs)), "std": float(np.std(aucs))})

json.dump(results, open(r"C:/EpiPrev/results/baselines_sklearn.json", "w"), indent=1)
print("\nWROTE baselines_sklearn.json  (%.1f min)" % ((time.time()-t0)/60))
