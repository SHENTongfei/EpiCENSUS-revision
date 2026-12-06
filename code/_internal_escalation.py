# -*- coding: utf-8 -*-
"""Escalation L4/L5: improve EF/precision by (a) seed+tower logit stacking and
(b) ranking-oriented head. Compare full metric suite vs RF on balanced->test.
Aims to close the EF@10/EF@5 gap (ankh 2.30/2.77 vs RF 2.61/3.26)."""
import os, csv
import numpy as np
from scipy.special import expit
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.ensemble import RandomForestClassifier
import torch, torch.nn as nn

SPL = r"C:/EpiPrev/data/splits"; ROW = r"C:/EpiPrev/data/row_embeddings"
ROW_FEAT = r"C:/EpiPrev/data/row_features.npz"
OUT = r"C:/EpiPrev/results/internal_escalation_rank.json"

def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f: rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])
bal_ids, bal_y = load_split("train_balanced"); test_ids, test_y = load_split("test")
def ld(p):
    d = np.load(p, allow_pickle=False); return np.asarray(d["X"], dtype=np.float32), [str(s) for s in d["ids"]]
def sub(X, ids):
    idx = {rid: i for i, rid in enumerate(ids)}
    return X[[idx[i] for i in bal_ids]], X[[idx[i] for i in test_ids]]
F_rf, ids_r = ld(ROW_FEAT); Xrf_tr, Xrf_te = sub(F_rf, ids_r)

feats = {}
for k, f in [("ankh","ankh_base"), ("650M","esm2_650M"), ("esm3","esm3_meanmax"), ("35M","esm2_35M")]:
    X, ids = ld(os.path.join(ROW, f + ".npz"))
    feats[k] = sub(X, ids)

def metrics(y, s):
    k10 = max(int(len(y)*0.1), 1); k5 = max(int(len(y)*0.05), 1); k05 = max(int(len(y)*0.005), 1)
    o = np.argsort(-s)
    return {"auroc": roc_auc_score(y, s), "mcc": matthews_corrcoef(y, (s>=0.5).astype(int)),
            "p@10": float(y[o[:k10]].mean()), "ef10": float(y[o[:k10]].mean()/max(y.mean(),1e-9)),
            "ef5": float(y[o[:k5]].mean()/max(y.mean(),1e-9)), "p@0.5": float(y[o[:k05]].mean())}

def train(Xtr, Xte, seed, loss="bce", epochs=200, h=128, lr=5e-4):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1], h), nn.ReLU(), nn.Dropout(0.2), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-5)
    Xt = torch.tensor(Xtr); yt = torch.tensor(bal_y, dtype=torch.float32).view(-1, 1)
    if loss == "bce":
        L = nn.BCEWithLogitsLoss()
        for _ in range(epochs): opt.zero_grad(); L(net(Xt), yt).backward(); opt.step()
    elif loss == "rank":  # pairwise logistic rank loss on mini-batches
        for _ in range(epochs):
            perm = torch.randperm(len(Xt))
            for b in range(0, len(Xt), 256):
                idx = perm[b:b+256]; Xb, yb = Xt[idx], yt[idx]
                logit = net(Xb)
                # pairwise margin: positive > negative
                ip = torch.where(yb.view(-1) > 0.5)[0]; ig = torch.where(yb.view(-1) <= 0.5)[0]
                if len(ip) > 0 and len(ig) > 0:
                    diff = logit[ip][:, 0].unsqueeze(1) - logit[ig][:, 0].unsqueeze(0)  # [np, ng]
                    loss_v = torch.log1p(torch.exp(-diff)).mean()
                    opt.zero_grad(); loss_v.backward(); opt.step()
    net.eval()
    with torch.no_grad(): return expit(net(torch.tensor(Xte)).numpy().ravel())

def rf_scores(Xtr, Xte, seed):
    return RandomForestClassifier(n_estimators=300, random_state=seed).fit(Xtr, bal_y).predict_proba(Xte)[:, 1]

# RF reference
res = {}
rfm = [metrics(test_y, rf_scores(Xrf_tr, Xrf_te, s)) for s in range(5)]
res["rf"] = {k: [float(np.mean([m[k] for m in rfm])), float(np.std([m[k] for m in rfm]))] for k in rfm[0]}
print("RF  ", {k: "%.3f" % v[0] for k, v in res["rf"].items()})

# (1) ankh + esm2_650M logit-stack (variance reduction, L4)
def stack_preds(keys, seed):
    sc = np.zeros(len(test_y))
    for k in keys:
        Xtr, Xte = feats[k]
        s = train(Xtr, Xte, seed, "bce")
        sc += np.log((s+1e-9)/(1-s+1e-9))
    return expit(np.clip(sc, -30, 30))
for keys, tag in [(("ankh","650M"),"stack_ankh650"), (("ankh","650M","esm3"),"stack_ankh650esm3"), (("ankh","650M","esm3","35M"),"stack_4t")]:
    m = [metrics(test_y, stack_preds(keys, s)) for s in range(5)]
    res[tag] = {k: [float(np.mean([x[k] for x in m])), float(np.std([x[k] for x in m]))] for k in m[0]}
    print("%-16s"%tag, {k: "%.3f"%v[0] for k, v in res[tag].items()})

# (2) ranking head on ankh+650M concat
Xcat_tr = np.concatenate([feats["ankh"][0], feats["650M"][0]], 1).astype(np.float32)
Xcat_te = np.concatenate([feats["ankh"][1], feats["650M"][1]], 1).astype(np.float32)
for loss in ["bce", "rank"]:
    m = [metrics(test_y, train(Xcat_tr, Xcat_te, s, loss)) for s in range(5)]
    tag = "concat_ankh650_%s" % loss
    res[tag] = {k: [float(np.mean([x[k] for x in m])), float(np.std([x[k] for x in m]))] for k in m[0]}
    print("%-16s"%tag, {k: "%.3f"%v[0] for k, v in res[tag].items()})

import json; json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("WROTE", OUT)