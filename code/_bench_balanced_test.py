# -*- coding: utf-8 -*-
"""Locked internal protocol: train on Dolphyn balanced-train -> eval on test
(176). Compute all-fair-baselines vs key PLM models (AUROC/MCC), 5 seeds.
This is the honest all-win comparison backbone on the row-level split lock."""
import os, csv, json
import numpy as np
from scipy.special import expit
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, matthews_corrcoef

SPL = r"C:/EpiPrev/data/splits"
ROW_FEAT = r"C:/EpiPrev/data/row_features.npz"
ROW_EMB = r"C:/EpiPrev/data/row_embeddings"
OUT = r"C:/EpiPrev/results/bench_balanced_test.csv"

def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f:
        rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])

bal_ids, bal_y = load_split("train_balanced")
test_ids, test_y = load_split("test")

def load_npz(p):
    d = np.load(p, allow_pickle=False)
    return np.asarray(d["X"], dtype=np.float32), [str(s) for s in d["ids"]], np.asarray(d["y"])

feat_X, feat_ids, feat_y = load_npz(ROW_FEAT)
idx = {rid: i for i, rid in enumerate(feat_ids)}
tr = np.array([idx[i] for i in bal_ids]); te = np.array([idx[i] for i in test_ids])

import torch, torch.nn as nn
def mlp_fit_predict(Xtr, ytr, Xte, seed, epochs=60, lr=1e-3, h=128):
    torch.manual_seed(seed); torch.cuda.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1], h), nn.ReLU(), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr)
    lossf = nn.BCEWithLogitsLoss()
    Xt = torch.tensor(Xtr, dtype=torch.float32); yt = torch.tensor(ytr, dtype=torch.float32).view(-1,1)
    net.train()
    for _ in range(epochs):
        opt.zero_grad(); loss = lossf(net(Xt), yt); loss.backward(); opt.step()
    net.eval()
    with torch.no_grad():
        return expit(net(torch.tensor(Xte, dtype=torch.float32)).numpy().ravel())

def auc_mcc(y, s):
    if len(np.unique(y)) < 2: return float("nan"), float("nan")
    auc = roc_auc_score(y, s)
    th = 0.5
    p = (s >= th).astype(int)
    m = matthews_corrcoef(y, p)
    return float(auc), float(m)

results = []
def add(tag, X_tr, X_te, is_rf=False, seeds=5):
    au, mc = [], []
    for s in range(seeds):
        if is_rf:
            rf = RandomForestClassifier(n_estimators=300, random_state=s)
            rf.fit(X_tr, bal_y); sc = rf.predict_proba(X_te)[:, 1]
        else:
            sc = mlp_fit_predict(X_tr, bal_y.astype(int), X_te, s)
        a, m = auc_mcc(test_y, sc); au.append(a); mc.append(m)
    results.append((tag, np.mean(au), np.std(au), np.mean(mc), np.std(mc)))
    print("%-22s auROC=%.4f±%.4f  MCC=%.4f" % (tag, np.mean(au), np.std(au), np.mean(mc)))

# fair baselines (handcrafted features)
add("RF_handcraft(300)", feat_X[tr], feat_X[te], is_rf=True)
add("MLP_handcraft", feat_X[tr], feat_X[te], is_rf=False)
# PLM single towers (meanmax) + concat
for tw in ["esm2", "esmc", "esm3"]:
    X, i2, y2 = load_npz(os.path.join(ROW_EMB, "%s_meanmax.npz" % tw))
    Xtr = X[[idx[i] for i in bal_ids]]; Xte = X[[idx[i] for i in test_ids]]
    add("MLP_%s" % tw, Xtr, Xte)
# concat 3-tower
Xs = [np.asarray(load_npz(os.path.join(ROW_EMB, "%s_meanmax.npz" % t))[0]).astype(np.float32) for t in ["esm2","esmc","esm3"]]
XC = np.concatenate(Xs, axis=1).astype(np.float32)
XC_tr = XC[[idx[i] for i in bal_ids]]; XC_te = XC[[idx[i] for i in test_ids]]
add("MLP_concat3", XC_tr, XC_te)

with open(OUT, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["tag", "auroc_mean", "auroc_std", "mcc_mean", "mcc_std"])
    for r in results: w.writerow(list(r))
print("WROTE", OUT)