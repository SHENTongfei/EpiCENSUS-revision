# -*- coding: utf-8 -*-
"""External-1 VRC validation: score VRC 50-mers with the FROZEN internal
ankh model (trained on balanced PEDS, then untouched) and compare AUROC vs
(a) Dolphyn published validation probabilities (strongest fair baseline) and
(b) a composition-feature RF baseline trained on internal, applied to VRC.
Model is frozen -- VRC labels used ONCE for evaluation only (no tuning)."""
import os, csv, json
import numpy as np
from scipy.special import expit
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.ensemble import RandomForestClassifier
import torch, torch.nn as nn

SPL = r"C:/EpiPrev/data/splits"
ROW = r"C:/EpiPrev/data/row_embeddings"
ROW_FEAT = r"C:/EpiPrev/data/row_features.npz"
VRC_EMB = r"C:/EpiPrev/data/external/vrc7k/embeddings/vrc"
VRC_LAB = r"C:/EpiPrev/data/external/vrc7k/vrc7k_labels.npy"
VRC_IDS = r"C:/EpiPrev/data/external/vrc7k/vrc7k_ids.txt"
DOLPHYN_PROBS = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/validation_peptide_probabilities.json"
VC_CSV = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/VRC_reactivity_validation.csv"
OUT = r"C:/EpiPrev/results/ext1_vrc_validation.json"

def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f: rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])
bal_ids, bal_y = load_split("train_balanced")

# internal ankh embeddings + labels (train set for the frozen model)
def ld(p):
    d = np.load(p, allow_pickle=False); return np.asarray(d["X"], dtype=np.float32), [str(s) for s in d["ids"]]
AX, ids_a = ld(os.path.join(ROW, "ankh_base.npz"))
idx = {rid: i for i, rid in enumerate(ids_a)}
AXtr = AX[[idx[i] for i in bal_ids]]

# VRC labels + id order
vlab = np.load(VRC_LAB)
vids = [l.strip() for l in open(VRC_IDS, encoding="utf-8") if l.strip()]
print("VRC labels=%d ids=%d" % (len(vlab), len(vids)))

# load VRC ankh embedding
for tw in ["ankh_base", "esm2_650M"]:
    zf = os.path.join(VRC_EMB, tw, "embeddings.npz")
    if not os.path.exists(zf):
        print(tw, "EMB MISSING"); 
# ankh VRC
zankh = np.load(os.path.join(VRC_EMB, "ankh_base", "embeddings.npz"), allow_pickle=False)["arr"]
print("VRC ankh emb shape", np.asarray(zankh).shape)

# FROZEN internal ankh MLP: train on balanced PEDS, score VRC (no VRC tuning)
def train_head(Xtr, seed, h=128, lr=5e-4, epochs=200):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1], h), nn.ReLU(), nn.Dropout(0.2), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-5)
    Xt = torch.tensor(Xtr); yt = torch.tensor(bal_y, dtype=torch.float32).view(-1, 1)
    L = nn.BCEWithLogitsLoss()
    for _ in range(epochs): opt.zero_grad(); L(net(Xt), yt).backward(); opt.step()
    return net
def score(net, X):
    net.eval()
    with torch.no_grad(): return expit(net(torch.tensor(np.asarray(X, dtype=np.float32))).numpy().ravel())

nets = [train_head(AXtr, s) for s in range(5)]
VX = np.asarray(zankh, dtype=np.float32)
scores = np.mean([score(n, VX) for n in nets], axis=0)

def metrics(y, s):
    k10 = max(int(len(y)*0.1), 1); k5 = max(int(len(y)*0.05), 1)
    o = np.argsort(-s)
    return {"auroc": roc_auc_score(y, s), "mcc": matthews_corrcoef(y,(s>=0.5).astype(int)),
            "p@10": float(y[o[:k10]].mean()), "ef10": float(y[o[:k10]].mean()/max(y.mean(),1e-9)),
            "ef5": float(y[o[:k5]].mean()/max(y.mean(),1e-9))}

my = metrics(vlab, scores)
print("MY ankh-ext VRC:", {k: "%.4f" % v for k, v in my.items()})

# Dolphyn published baseline
dp = json.load(open(DOLPHYN_PROBS, encoding="utf-8"))
# per-peptide score = mean of per-sample probabilities; align to vids by u_pep_id order
rows = list(csv.DictReader(open(VC_CSV, encoding="utf-8")))
uid_order = [r["u_pep_id"] for r in rows]
dp_scores = []
miss = 0
for uid in uid_order:
    v = dp.get(uid)
    if v is None: dp_scores.append(np.nan); miss += 1
    else: dp_scores.append(float(np.mean(v)))
dp_scores = np.array(dp_scores)
mask = ~np.isnan(dp_scores)
print("Dolphyn probs aligned=%d/%d" % (int(mask.sum()), len(uid_order)))
dol = metrics(vlab[mask], dp_scores[mask])
print("Dolphyn published VRC:", {k: "%.4f" % v for k, v in dol.items()})

# composition RF baseline trained on internal, scored on VRC
AA = "ACDEFGHIKLMNPQRSTVWY"
def comp(seqs):
    X = np.zeros((len(seqs), 20))
    for i, s in enumerate(seqs):
        for c in s: X[i, AA.index(c)] += 1
    return X / np.clip(X.sum(1, keepdims=True), 1e-9, None)
# internal composition from row_features ids -> peptides
import csv as _c
r2p = {}
with open(r"C:/EpiPrev/data/processed/row2peptide.tsv", encoding="utf-8") as f:
    next(f)
    for ln in f:
        a = ln.strip().split("\t")
        if len(a) >= 2: r2p[a[0]] = a[1]
pep_tr = [r2p[i] for i in bal_ids]
Xc_tr = comp(pep_tr)
vpep = [uid.split("_",2)[-1] for uid in uid_order]
Xc_te = comp(vpep)
rf = RandomForestClassifier(n_estimators=300, random_state=0).fit(Xc_tr, bal_y)
rf_s = rf.predict_proba(Xc_te)[:, 1]
comp_rf = metrics(vlab, rf_s)
print("RF(composition) VRC:", {k: "%.4f" % v for k, v in comp_rf.items()})

import json
json.dump({"protocol": "external-1 VRC, frozen internal ankh model (untouched), n=7226 50-mer, label min>=1 (3692 pos)",
           "my_ankh": my, "dolphyn_published": dol, "rf_composition": comp_rf},
          open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("WROTE", OUT)