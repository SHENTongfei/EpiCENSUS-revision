# -*- coding: utf-8 -*-
"""Screen prot_t5_xl single tower on balanced->test (adds to the tower screen)."""
import os, json, csv
import numpy as np
from scipy.special import expit
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn

EB = r"C:/EpiPrev/data/peds_15mer/eb_embeddings/peds"
ROW = r"C:/EpiPrev/data/row_embeddings"
R2P = r"C:/EpiPrev/data/processed/row2peptide.tsv"
LAB = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata/peds_labels_15mer.csv"
SPL = r"C:/EpiPrev/data/splits"

with open(LAB, encoding="utf-8") as f:
    rr = csv.reader(f); next(rr)
    row_ids = [x[0] for x in rr if x and x[0]]
lab = {}
with open(LAB, encoding="utf-8") as f:
    r = csv.reader(f); next(r)
    for row in r:
        if row and row[0] and row[2].strip(): lab[row[0]] = int(float(row[2]))
r2p = {}
with open(R2P, encoding="utf-8") as f:
    next(f)
    for ln in f:
        a = ln.strip().split("\t")
        if len(a) >= 2: r2p[a[0]] = a[1]
def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f: rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])
bal_ids, _ = load_split("train_balanced"); test_ids, test_y = load_split("test")

def mlp_auc(Xtr, ytr, Xte, seed, epochs=150, h=128, lr=5e-4):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1], h), nn.ReLU(), nn.Dropout(0.2), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-5)
    lossf = nn.BCEWithLogitsLoss()
    Xt = torch.tensor(Xtr); yt = torch.tensor(ytr, dtype=torch.float32).view(-1, 1)
    for _ in range(epochs): opt.zero_grad(); lossf(net(Xt), yt).backward(); opt.step()
    net.eval()
    with torch.no_grad(): return roc_auc_score(test_y, expit(net(torch.tensor(Xte)).numpy().ravel()))

for tower, fname in [("prot_t5_xl", "prot_t5_xl")]:
    zf = os.path.join(EB, fname, "embeddings.npz")
    if not os.path.exists(zf): print(tower, "MISSING"); continue
    arr = np.asarray(np.load(zf, allow_pickle=False)["arr"], dtype=np.float32)
    meta = json.load(open(os.path.join(EB, fname, "meta.json"), encoding="utf-8"))
    uid2i = {u: i for i, u in enumerate(meta["ids"])}
    u2i = {u.split("_", 2)[2]: uid2i[u] for u in meta["ids"]}
    r2e = [u2i.get(r2p.get(rid), -1) for rid in row_ids]
    miss = sum(1 for x in r2e if x < 0)
    Xrow = arr[r2e]
    Xtr = Xrow[[r2e[row_ids.index(i)] for i in bal_ids]]
    Xte = Xrow[[r2e[row_ids.index(i)] for i in test_ids]]
    ytr = np.array([lab[i] for i in bal_ids])
    a = [mlp_auc(Xtr, ytr, Xte, s) for s in range(5)]
    print("%-12s shape=%s miss=%d AUROC=%.4f±%.4f" % (tower, Xrow.shape, miss, np.mean(a), np.std(a)))