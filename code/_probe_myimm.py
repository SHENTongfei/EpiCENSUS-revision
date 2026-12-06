# -*- coding: utf-8 -*-
"""Migration probe: prot_t5_xl hfc-trained -> MyImmunity external-2 eval.
MyImmunity is likely also gut-microbiome (HIV-exposed infant cohort) so may
transfer better than VRC (viral)."""
import os
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn

DEV = torch.device("cuda")
T = "prot_t5_xl"

def ld(path):
    return np.asarray(np.load(path, allow_pickle=False)["arr"], dtype=np.float32)

Xh_raw = ld(r"C:/EpiPrev/data/hfc_embeddings/hfc/%s/embeddings.npz" % T)
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
mu, sd = Xh_raw.mean(0), Xh_raw.std(0)+1e-8
Xh = ((Xh_raw-mu)/sd).astype(np.float32)
y_logit = np.clip(Yh,1e-4,1-1e-4); y_logit = np.log(y_logit/(1-y_logit)).astype(np.float32)

Xm_raw = ld(r"C:/EpiPrev/data/myimm_embeddings/myimm/%s/embeddings.npz" % T)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
Xm = ((Xm_raw-mu)/sd).astype(np.float32)
print("MyImm X=%s Ymean=%.3f" % (Xm.shape, Ym.mean()))

def train(X, yy, seed=0, epochs=300, h=192, drop=0.4, wd=1e-3):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(X.shape[1],h),nn.ReLU(),nn.Dropout(drop),
                        nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
    opt = torch.optim.Adam(net.parameters(), lr=6e-4, weight_decay=wd)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(yy, dtype=torch.float32, device=DEV).view(-1,1)
    L = nn.SmoothL1Loss()
    for _ in range(epochs): opt.zero_grad(); L(net(Xt),yt).backward(); opt.step()
    return net

nets = [train(Xh, y_logit, seed=s) for s in range(3)]
def pred(X):
    Xz = ((X-mu)/sd).astype(np.float32)
    ps = []
    for net in nets:
        net.eval()
        with torch.no_grad(): ps.append(net(torch.tensor(Xz, device=DEV)).cpu().numpy().ravel())
    return expit(np.clip(np.mean(ps,0),-30,30))

pm = pred(Xm_raw)
rho = spearmanr(Ym, pm)[0]
th = np.quantile(Ym, 0.9); yb = (Ym >= th).astype(int)
auc = roc_auc_score(yb, pm)
o = np.argsort(-pm); k10 = max(int(len(Ym)*0.10), 1)
ef = yb[o[:k10]].mean() / max(yb.mean(), 1e-9)
print("MyImmunity(n=%d): rho=%.4f  AUROC_top10=%.4f  EF@10=%.2f" % (len(Ym), rho, auc, ef))
print("(hfc internal rho=0.857; VRC cross rho=0.144)")

import json
json.dump({"tower":T,"MyImm":{"rho":float(rho),"AUROC_top10":float(auc),"EF10":float(ef)}},
          open(r"C:/EpiPrev/results/migration_probe_myimm.json","w"), ensure_ascii=False, indent=2)
print("WROTE migration_probe_myimm.json")