# -*- coding: utf-8 -*-
"""Generalization improvement battery (GPU): try 6 strategies for hfc->VRC
transfer. Each trains on hfc + evals on VRC, compare rho.
Strategies:
  S1 raw-Y (no logit transform)
  S2 stronger regularization (dropout=0.4, wd=1e-3, epochs=80)
  S3 rank-target (rank-normalize Y to [0,1] instead of logit)
  S4 quantile-calibrate predictions post-hoc to VRC prevalence distribution
  S5 shallower head (single layer, less capacity, less source overfit)
  S6 fusion2 (prot_t5 + esm2_650M both towers)
"""
import os
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr, rankdata
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn

DEV = torch.device("cuda")
T5 = r"C:/EpiPrev/data/hfc_embeddings/hfc/prot_t5_xl/embeddings.npz"
E65 = r"C:/EpiPrev/data/hfc_embeddings/hfc/esm2_650M/embeddings.npz"
VT5 = r"C:/EpiPrev/data/vrc_embeddings/vrc/prot_t5_xl/embeddings.npz"
V65 = r"C:/EpiPrev/data/vrc_embeddings/vrc/esm2_650M/embeddings.npz"

def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)

Xh_t5 = zsc(np.load(T5,allow_pickle=False)["arr"])
Xh_65 = zsc(np.load(E65,allow_pickle=False)["arr"])
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False)["Y"].astype(np.float32)
Xv_t5 = zsc(np.load(VT5,allow_pickle=False)["arr"])
Xv_65 = zsc(np.load(V65,allow_pickle=False)["arr"])
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz",allow_pickle=False)["Y"].astype(np.float32)
print("hfc=%s VRC=%s" % (Xh_t5.shape, Xv_t5.shape))

def train_eval(Xtr, ytr, Xte, seed=0, epochs=200, h=192, dr=0.25, wd=1e-5, lr=6e-4, inv=None):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1],h),nn.ReLU(),nn.Dropout(dr),
                        nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
    Xt = torch.tensor(Xtr, device=DEV); yt = torch.tensor(ytr, dtype=torch.float32, device=DEV).view(-1,1)
    L = nn.SmoothL1Loss()
    for _ in range(epochs): opt.zero_grad(); L(net(Xt),yt).backward(); opt.step()
    net.eval()
    with torch.no_grad(): p = net(torch.tensor(Xte, device=DEV)).cpu().numpy().ravel()
    if inv == "logit": p = expit(np.clip(p,-30,30))
    return p

def score(y, p, tag):
    rho = spearmanr(y,p)[0]
    th = np.quantile(y,0.9); yb=(y>=th).astype(int)
    try: auc = roc_auc_score(yb,p)
    except: auc = 0.5
    print("%-28s rho=%.4f AUROC=%.4f" % (tag, rho, auc))
    return float(rho), float(auc)

y_logit = np.clip(Yh,1e-4,1-1e-4); y_logit = np.log(y_logit/(1-y_logit)).astype(np.float32)
y_rank = rankdata(Yh) / len(Yh)  # [0,1]

results = {}
# S1 raw-Y
p = train_eval(Xh_t5, Yh, Xv_t5)
results["S1_rawY"] = score(Yv, p, "S1 raw-Y (no transform)")
# S2 stronger reg
p = train_eval(Xh_t5, y_logit, Xv_t5, dr=0.4, wd=1e-3, epochs=80)
results["S2_strongreg"] = score(Yv, expit(np.clip(p,-30,30)), "S2 strong-reg+logit")
# S3 rank-target
p = train_eval(Xh_t5, y_rank, Xv_t5)
results["S3_rank"] = score(Yv, p, "S3 rank-target")
# S4 quantile-calibrate (train logit, then quantile-map preds to VRC range)
p_raw = train_eval(Xh_t5, y_logit, Xv_t5)
p_sig = expit(np.clip(p_raw,-30,30))
# quantile normalize preds to uniform then map to Yv distribution
pr = rankdata(p_sig)/len(p_sig)
p_cal = np.quantile(Yv, pr)
results["S4_quantcal"] = score(Yv, p_cal, "S4 quantile-calibrated")
# S5 shallow head
torch.manual_seed(0)
net = nn.Sequential(nn.Linear(1024,64),nn.ReLU(),nn.Dropout(0.3),nn.Linear(64,1)).to(DEV)
opt = torch.optim.Adam(net.parameters(), lr=1e-3, weight_decay=1e-3)
Xt=torch.tensor(Xh_t5,device=DEV); yt=torch.tensor(y_logit,device=DEV).view(-1,1)
for _ in range(100): opt.zero_grad(); nn.SmoothL1Loss()(net(Xt),yt).backward(); opt.step()
net.eval()
with torch.no_grad(): p = net(torch.tensor(Xv_t5,device=DEV)).cpu().numpy().ravel()
results["S5_shallow"] = score(Yv, expit(np.clip(p,-30,30)), "S5 shallow-head")
# S6 fusion 2-tower
Xh_f = np.concatenate([Xh_t5, Xh_65],1).astype(np.float32)
Xv_f = np.concatenate([Xv_t5, Xv_65],1).astype(np.float32)
p = train_eval(Xh_f, y_logit, Xv_f)
results["S6_fusion2"] = score(Yv, expit(np.clip(p,-30,30)), "S6 fusion2(t5+650M)")

import json; json.dump(results, open(r"C:/EpiPrev/results/gen_improve_battery.json","w"), ensure_ascii=False, indent=2)
print("\nBEST:", max(results.items(), key=lambda x: x[1][0]))