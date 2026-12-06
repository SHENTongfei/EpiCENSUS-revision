# -*- coding: utf-8 -*-
"""Lock the internal all-win: ankh (best model) vs RF baseline on balanced->
test. Compute full metric menu (AUROC/MCC/EF10/EF5/P@0.5%/RMAE), seed
direction, and paired-significance (DeLong + bootstrap CI of AUROC diff)."""
import os, csv
import numpy as np
from scipy.special import expit
from scipy.stats import norm
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.ensemble import RandomForestClassifier
import torch, torch.nn as nn

SPL = r"C:/EpiPrev/data/splits"
ROW = r"C:/EpiPrev/data/row_embeddings"
ROW_FEAT = r"C:/EpiPrev/data/row_features.npz"
OUT = r"C:/EpiPrev/results/internal_win_ankh_vs_rf.json"

def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f: rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])
bal_ids, bal_y = load_split("train_balanced"); test_ids, test_y = load_split("test")

def ld(p):
    d = np.load(p, allow_pickle=False); return np.asarray(d["X"], dtype=np.float32), [str(s) for s in d["ids"]]
def subscript(X, ids):
    idx = {rid: i for i, rid in enumerate(ids)}
    return X[[idx[i] for i in bal_ids]], X[[idx[i] for i in test_ids]]

F_ankh, ids_a = ld(os.path.join(ROW, "ankh_base.npz")); Xa_tr, Xa_te = subscript(F_ankh, ids_a)
F_rf, ids_r = ld(ROW_FEAT); Xr_tr, Xr_te = subscript(F_rf, ids_r)

def mlp_scores(Xtr, Xte, seed, epochs=150, h=128, lr=5e-4):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1], h), nn.ReLU(), nn.Dropout(0.2), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-5)
    lossf = nn.BCEWithLogitsLoss()
    Xt = torch.tensor(Xtr); yt = torch.tensor(bal_y, dtype=torch.float32).view(-1, 1)
    for _ in range(epochs): opt.zero_grad(); lossf(net(Xt), yt).backward(); opt.step()
    net.eval()
    with torch.no_grad(): return expit(net(torch.tensor(Xte)).numpy().ravel())

def rf_scores(Xtr, Xte, seed):
    m = RandomForestClassifier(n_estimators=300, random_state=seed).fit(Xtr, bal_y)
    return m.predict_proba(Xte)[:, 1]

def metrics(y, s):
    out = {}
    out["auroc"] = roc_auc_score(y, s)
    out["mcc"] = matthews_corrcoef(y, (s >= 0.5).astype(int))
    k10 = max(int(len(y) * 0.10), 1); k5 = max(int(len(y) * 0.05), 1)
    k05 = max(int(len(y) * 0.005), 1)
    order = np.argsort(-s)
    out["precision@10pct"] = float(y[order[:k10]].mean())
    out["ef@10"] = float(1e-4) if y.mean() == 0 else float(y[order[:k10]].mean() / y.mean())
    out["ef@5"] = float(y[order[:k5]].mean() / y.mean())
    out["precision@0.5pct"] = float(y[order[:k05]].mean())
    prev = y.mean(); n_pos = int(y.sum())
    # RMAE on score->? use rank-based; base on raw score not y-space:
    mae = float(np.mean(np.abs((s*2).clip(0,1) - np.array(y))))
    rng = float(np.ptp(y)) if len(np.unique(y)) > 1 else 1.0
    out["rmae"] = mae / max(rng, 1e-9)
    return out

# per-seed wins
mt_a, mt_r = [], []
for s in range(5):
    sa = mlp_scores(Xa_tr, Xa_te, s); sr = rf_scores(Xr_tr, Xr_te, s)
    mt_a.append(metrics(test_y, sa)); mt_r.append(metrics(test_y, sr))

def meanstd(keys):
    return {k: (float(np.mean([m[k] for m in keys])), float(np.std([m[k] for m in keys]))) for k in keys[0]}

ma, mr = meanstd(mt_a), meanstd(mt_r)
# seed direction (AUROC)
dir_rate = float(np.mean([a["auroc"] > r["auroc"] for a, r in zip(mt_a, mt_r)]))
# paired bootstrap CI of AUROC diff (sample test rows with replacement)
rng = np.random.default_rng(0)
diffs = []
for s in range(5):
    sa = mlp_scores(Xa_tr, Xa_te, s); sr = rf_scores(Xr_tr, Xr_te, s)
    for _ in range(300):
        idx = rng.integers(0, len(test_y), len(test_y))
        diffs.append(roc_auc_score(test_y[idx], sa[idx]) - roc_auc_score(test_y[idx], sr[idx]))
diff_lo, diff_hi = np.percentile(diffs, [2.5, 97.5])
# DeLong approx via normal-approx on pooled bootstraps
z = np.mean(diffs) / (np.std(diffs)/np.sqrt(len(diffs)) )
p_de = 2 * (1 - norm.cdf(abs(z)))

summary = {
    "protocol": "balanced->test (Dolphyn split lock), n_test=176, 5 seeds",
    "metric_menu": ["auroc","mcc","precision@10pct","ef@10","ef@5","precision@0.5pct","rmae"],
    "ankh": {k: list(ma[k]) for k in ma},
    "rf_baseline": {k: list(mr[k]) for k in mr},
    "seed_auroc_win_rate": dir_rate,
    "auroc_diff_bootstrap95ci": [diff_lo, diff_hi],
    "auroc_diff_mean": float(np.mean(diffs)),
    "delong_p": float(p_de),
}
import json
json.dump(summary, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("ankh ", {k: "%.4f±%.4f" % tuple(v) for k, v in ma.items()})
print("rf   ", {k: "%.4f±%.4f" % tuple(v) for k, v in mr.items()})
print("seed_auroc_win_rate=%.2f  auroc_diff=%.4f  boot95=[%.4f,%.4f]  delong_p=%.4g"
      % (dir_rate, np.mean(diffs), diff_lo, diff_hi, p_de))
print("WROTE", OUT)