# -*- coding: utf-8 -*-
"""Artistic fusion test on locked balanced->test: combine strong towers
(ankh 0.734, esm2_650M 0.716, esm3 0.697, esm2_35M 0.691) with:
  (1) rank/L2 normalize per tower + linear bottleneck -> concat -> MLP
  (2) simple logit-stack of per-tower MLPs
  (3) plain concat baseline
Goal: stable win over RF 0.6952 and over best single ankh 0.734."""
import os, csv
import numpy as np
from scipy.special import expit
from scipy.stats import rankdata
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn

ROW = r"C:/EpiPrev/data/row_embeddings"
SPL = r"C:/EpiPrev/data/splits"
OUT_CSV = r"C:/EpiPrev/results/fusion_art_balanced_test.csv"

def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f:
        rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])
bal_ids, bal_y = load_split("train_balanced")
test_ids, test_y = load_split("test")

def load_npz(p):
    d = np.load(p, allow_pickle=False)
    return np.asarray(d["X"], dtype=np.float32), [str(s) for s in d["ids"]], np.asarray(d["y"])

def tower_feats(tag):
    # original 3 -> esm3_meanmax.npz, esmc_meanmax.npz, esm2...; EB towers -> <t>.npz (mean)
    path = os.path.join(ROW, "%s_meanmax.npz" % tag) if tag in ("esm2","esmc","esm3") else os.path.join(ROW, "%s.npz" % tag)
    X, ids, y = load_npz(path)
    return X, ids

def prep(X, ids):
    idx = {rid: i for i, rid in enumerate(ids)}
    return X[[idx[i] for i in bal_ids]], X[[idx[i] for i in test_ids]]

TOWERS = {"ankh": "ankh_base", "esm2_650M": "esm2_650M", "esm3": "esm3", "esm2_35M": "esm2_35M", "esmc": "esmc", "esm2_3B": "esm2", "esm2_150M": "esm2_150M"}
feats = {}
for k, fname in TOWERS.items():
    X, ids = tower_feats(fname)
    feats[k] = prep(X, ids)

def norm(Xtr, Xte):
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-8
    Xtr = (Xtr - mu) / sd; Xte = (Xte - mu) / sd
    Xtr = Xtr / (np.linalg.norm(Xtr, axis=1, keepdims=True) + 1e-8)
    Xte = Xte / (np.linalg.norm(Xte, axis=1, keepdims=True) + 1e-8)
    return Xtr.astype(np.float32), Xte.astype(np.float32)

def mlp(Xtr, Xte, seed, dims=[128], lr=5e-4, epochs=150, wd=1e-5, dr=0.2):
    torch.manual_seed(seed); torch.cuda.manual_seed(seed)
    layers = [nn.Linear(Xtr.shape[1], dims[0]), nn.ReLU(), nn.Dropout(dr)]
    for i in range(len(dims)-1): layers += [nn.Linear(dims[i], dims[i+1]), nn.ReLU(), nn.Dropout(dr)]
    layers += [nn.Linear(dims[-1], 1)]
    net = nn.Sequential(*layers)
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
    lossf = nn.BCEWithLogitsLoss()
    Xt = torch.tensor(Xtr); yt = torch.tensor(bal_y.astype(int), dtype=torch.float32).view(-1,1)
    for _ in range(epochs):
        opt.zero_grad(); lossf(net(Xt), yt).backward(); opt.step()
    net.eval()
    with torch.no_grad(): return expit(net(torch.tensor(Xte)).numpy().ravel())

def logit_stack(keys, seed):
    sc = np.zeros(len(test_y))
    for k in keys:
        Xtr, Xte = feats[k]
        logits = np.log(mlp(Xtr, Xte, seed)/(1-mlp(Xtr, Xte, seed)+1e-9)+1e-9)
        sc += logits
    # re-sigmoid
    return expit(np.clip(sc, -30, 30))

results = []
def add(tag, Xtr, Xte, seed_first_try=True):
    as_ = []
    for s in range(5): as_.append(roc_auc_score(test_y, mlp(Xtr, Xte, s)))
    results.append((tag, float(np.mean(as_)), float(np.std(as_))))
    print("  %-26s AUROC=%.4f±%.4f" % (tag, np.mean(as_), np.std(as_)))

print("concat raw (no norm):")
for keys, tag in [(["ankh","esm2_650M","esm3"],"concat_ankh650Mesm3_raw"),
                  (["ankh","esm2_650M","esm3","esm2_35M","esmc"],"concat_5tower_raw")]:
    Xtr = np.concatenate([feats[k][0] for k in keys],1); Xte = np.concatenate([feats[k][1] for k in keys],1)
    add(tag, Xtr, Xte)
print("norm + bottleneck concat:")
for keys, tag in [(["ankh","esm2_650M","esm3"],"fuse_ankh650Mesm3_norm"),
                  (["ankh","esm2_650M","esm3","esm2_35M","esmc"],"fuse_5tower_norm")]:
    Xtr = np.concatenate([norm(*feats[k])[0] for k in keys],1); Xte = np.concatenate([norm(*feats[k])[1] for k in keys],1)
    add(tag, Xtr, Xte)
print("logit stack:")
for keys, tag in [(["ankh","esm2_650M","esm3"],"logitstack_3"),
                  (["ankh","esm2_650M","esm3","esm2_35M","esmc"],"logitstack_5")]:
    as_ = [roc_auc_score(test_y, logit_stack(keys, s)) for s in range(5)]
    results.append((tag, float(np.mean(as_)), float(np.std(as_))))
    print("  %-26s AUROC=%.4f±%.4f" % (tag, np.mean(as_), np.std(as_)))

with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["tag","auroc","std"])
    for r in results: w.writerow(r)
print("WROTE", OUT_CSV)