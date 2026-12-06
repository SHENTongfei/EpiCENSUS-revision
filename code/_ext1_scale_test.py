# -*- coding: utf-8 -*-
"""Test whether external-1 VRC frozen-transfer loss is a LENGTH-SCALE artifact.
Idea: internal head trained on mean-pooled 15-mer ankh embeddings; VRC 50-mer
mean-pool embeddings have a different feature scale. Standardize VRC features
by internal-train per-feature stats before scoring -> does AUROC recover?"""
import os, csv
import numpy as np
from scipy.special import expit
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn

SPL = r"C:/EpiPrev/data/splits"; ROW = r"C:/EpiPrev/data/row_embeddings"
VRC_EMB = r"C:/EpiPrev/data/external/vrc7k/embeddings/vrc/ankh_base/embeddings.npz"
VRC_LAB = r"C:/EpiPrev/data/external/vrc7k/vrc7k_labels.npy"

def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f: rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])
bal_ids, bal_y = load_split("train_balanced")
def ld(p):
    d = np.load(p, allow_pickle=False); return np.asarray(d["X"], dtype=np.float32), [str(s) for s in d["ids"]]
AX, ids_a = ld(os.path.join(ROW, "ankh_base.npz"))
idx = {rid: i for i, rid in enumerate(ids_a)}
AXtr = AX[[idx[i] for i in bal_ids]]          # internal train (15-mer)
VX = np.asarray(np.load(VRC_EMB, allow_pickle=False)["arr"], dtype=np.float32)  # VRC 50-mer
vlab = np.load(VRC_LAB)

print("internal 15mer emb: mean=%.3f std=%.3f  per-feat std range=%.2f-%.2f" %
      (AXtr.mean(), AXtr.std(), AXtr.std(0).min(), AXtr.std(0).max()))
print("VRC 50mer emb:      mean=%.3f std=%.3f  per-feat std range=%.2f-%.2f" %
      (VX.mean(), VX.std(), VX.std(0).min(), VX.std(0).max()))

def train_head(Xtr, seed, h=128, lr=5e-4, epochs=200):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1], h), nn.ReLU(), nn.Dropout(0.2), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-5)
    Xt = torch.tensor(Xtr); yt = torch.tensor(bal_y.astype(int), dtype=torch.float32).view(-1,1)
    L = nn.BCEWithLogitsLoss()
    for _ in range(epochs): opt.zero_grad(); L(net(Xt), yt).backward(); opt.step()
    return net
def score(net, X):
    net.eval()
    with torch.no_grad(): return expit(net(torch.tensor(np.asarray(X,dtype=np.float32))).numpy().ravel())

nets = [train_head(AXtr, s) for s in range(5)]

# (1) raw VRC
s_raw = np.mean([score(n, VX) for n in nets], 0)
print("RAW  VRC AUROC = %.4f" % roc_auc_score(vlab, s_raw))

# (2) VRC standardized by internal-train stats
mu, sd = AXtr.mean(0), AXtr.std(0) + 1e-8
VXs = (VX - mu) / sd
s_std = np.mean([score(n, VXs) for n in nets], 0)
print("STD  VRC AUROC = %.4f  (standardized by internal-train mean/std)" % roc_auc_score(vlab, s_std))

# (3) VRC L2-normalized then standardized by internal L2-normalized stats
def l2(X): return X/(np.linalg.norm(X,axis=1,keepdims=True)+1e-8)
mu2, sd2 = l2(AXtr).mean(0), l2(AXtr).std(0)+1e-8
VXl2s = (l2(VX)-mu2)/sd2
s_l2 = np.mean([score(n, VXl2s) for n in nets], 0)
print("L2STD VRC AUROC = %.4f" % roc_auc_score(vlab, s_l2))

import json
json.dump({"raw": float(roc_auc_score(vlab,s_raw)), "std": float(roc_auc_score(vlab,s_std)),
           "l2std": float(roc_auc_score(vlab,s_l2)),
           "int15_mean":float(AXtr.mean()). item() if hasattr(AXtr.mean(),'item') else float(AXtr.mean()),
           "vrc50_mean":float(VX.mean()),
           "int15_std":float(AXtr.std()), "vrc50_std":float(VX.std())},
          open(r"C:/EpiPrev/results/ext1_vrc_scale_test.json","w"), ensure_ascii=False, indent=2)
print("WROTE results")