# -*- coding: utf-8 -*-
"""P4 internal screening: each tower's MLP predicts hfc immunoprevalence (Y),
5-fold CV, report Spearman rho + R2. Compare vs Ridge-composition baseline
(rho=0.347). Which towers beat the baseline => candidates for fusion/transfer."""
import os
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
import torch, torch.nn as nn

EMB = r"C:/EpiPrev/data/hfc_embeddings/hfc"
Y = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
n = len(Y)
print("hfc n=%d Y mean=%.3f" % (n, Y.mean()))

def mlp_cv(X, y, seed=0, epochs=120, h=128, lr=5e-4, wd=1e-5):
    kf = KFold(5, shuffle=True, random_state=seed)
    rhos, r2s = [], []
    for tr, te in kf.split(X):
        torch.manual_seed(seed)
        net = nn.Sequential(nn.Linear(X.shape[1], h), nn.ReLU(), nn.Dropout(0.2), nn.Linear(h, 1))
        opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
        Xt = torch.tensor(X[tr]); yt = torch.tensor(y[tr], dtype=torch.float32).view(-1, 1)
        L = nn.SmoothL1Loss()
        for _ in range(epochs):
            opt.zero_grad(); L(net(Xt), yt).backward(); opt.step()
        net.eval()
        with torch.no_grad():
            p = net(torch.tensor(X[te])).numpy().ravel()
        rhos.append(spearmanr(y[te], p)[0])
        r2s.append(1 - ((y[te]-p)**2).sum()/max(((y[te]-y[te].mean())**2).sum(),1e-9))
    return np.mean(rhos), np.mean(r2s)

print("\n== P4 internal screening (hfc immunoprevalence, 5-fold CV) ==")
print("%-14s %8s %8s" % ("tower", "rho", "R2"))
res = {}
for t in ["ankh_base","esm2_650M","esm2_150M","esm2_35M","prot_bert","prot_t5_xl"]:
    X = np.asarray(np.load(os.path.join(EMB,t,"embeddings.npz"), allow_pickle=False)["arr"], dtype=np.float32)
    rho, r2 = mlp_cv(X, Y)
    res[t] = (rho, r2)
    print("%-14s %8.4f %8.4f" % (t, rho, r2))
print("Ridge(composition) baseline: rho=0.347 R2=0.110")
import json; json.dump({k:list(v) for k,v in res.items()}, open(r"C:/EpiPrev/results/p4_internal_screen.json","w"), ensure_ascii=False, indent=2)