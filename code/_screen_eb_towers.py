# -*- coding: utf-8 -*-
"""Build row-level embeddings for EB towers + single-tower screening on
balanced->test (Dolphyn locked protocol). Which towers clear RF 0.6952 bar?"""
import os, json, csv
import numpy as np
from scipy.special import expit
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn

EB = r"C:/EpiPrev/data/peds_15mer/eb_embeddings/peds"
ROW_EMB = r"C:/EpiPrev/data/row_embeddings"
R2P = r"C:/EpiPrev/data/processed/row2peptide.tsv"
LAB = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata/peds_labels_15mer.csv"
SPL = r"C:/EpiPrev/data/splits"
os.makedirs(ROW_EMB, exist_ok=True)

# row order + labels (source)
with open(LAB, encoding="utf-8") as f:
    rr = csv.reader(f); next(rr)
    row_ids = [x[0] for x in rr if x and x[0]]
lab = {}
with open(LAB, encoding="utf-8") as f:
    r = csv.reader(f); next(r)
    for row in r:
        if row and row[0] and row[2].strip(): lab[row[0]] = int(float(row[2]))
y = np.array([lab.get(rid, -1) for rid in row_ids], dtype=int)

r2p = {}
with open(R2P, encoding="utf-8") as f:
    next(f)
    for ln in f:
        a = ln.strip().split("\t")
        if len(a) >= 2: r2p[a[0]] = a[1]

def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f:
        rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])
bal_ids, _ = load_split("train_balanced")
test_ids, test_y = load_split("test")

def uniq2pep(uid): return uid.split("_", 2)[2]

def mlp_auc(Xtr, ytr, Xte, seed, epochs=120, h=128, lr=5e-4):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1], h), nn.ReLU(), nn.Dropout(0.2), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-5)
    lossf = nn.BCEWithLogitsLoss()
    Xt = torch.tensor(Xtr); yt = torch.tensor(ytr, dtype=torch.float32).view(-1, 1)
    for _ in range(epochs):
        opt.zero_grad(); lossf(net(Xt), yt).backward(); opt.step()
    net.eval()
    with torch.no_grad(): sc = expit(net(torch.tensor(Xte)).numpy().ravel())
    return roc_auc_score(test_y, sc)

towers = ["esm2_150M", "esm2_35M", "esm2_650M", "prot_bert", "ankh_base"]
lines = []
for t in towers:
    zf = os.path.join(EB, t, "embeddings.npz")
    if not os.path.exists(zf): print(t, "MISSING"); continue
    arr = np.asarray(np.load(zf, allow_pickle=False)["arr"], dtype=np.float32)
    meta = json.load(open(os.path.join(EB, t, "meta.json"), encoding="utf-8"))
    uids = meta["ids"]
    uid2idx = {u: i for i, u in enumerate(uids)}
    uniq2idx = {uniq2pep(u): uid2idx[u] for u in uids}
    # row -> unique idx
    r2e = []
    miss = 0
    for rid in row_ids:
        pep = r2p.get(rid)
        i = uniq2idx.get(pep)
        if i is None: r2e.append(-1); miss += 1
        else: r2e.append(i)
    Xrow = arr[r2e]
    np.savez(os.path.join(ROW_EMB, "%s.npz" % t), X=Xrow, ids=np.array(row_ids), y=y)
    idx = {rid: i for i, rid in enumerate(row_ids)}
    Xtr = Xrow[[idx[i] for i in bal_ids]]; Xte = Xrow[[idx[i] for i in test_ids]]
    a = [mlp_auc(Xtr, y[list(idx.values())][:0] if False else y[[idx[i] for i in bal_ids]].astype(int), Xte, s) for s in range(5)]
    msg = "%-12s shape=%s miss=%d AUROC=%.4f±%.4f" % (t, Xrow.shape, miss, np.mean(a), np.std(a))
    print(msg); lines.append(msg)

with open(r"C:/EpiPrev/results/eb_single_tower_screen.csv", "w", encoding="utf-8") as f:
    f.write("\n".join(lines))
print("WROTE screen csv")