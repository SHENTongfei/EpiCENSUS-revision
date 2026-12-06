# -*- coding: utf-8 -*-
"""MIGRATION PROBE v1 (single-tower prot_t5_xl): train on hfc, freeze, eval on
VRC immunoprevalence. Fast first answer on cross-antigen transfer."""
import os
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn

DEV = torch.device("cpu"); torch.set_num_threads(16)
T = "prot_t5_xl"

def ld(path):
    return np.asarray(np.load(path, allow_pickle=False)["arr"], dtype=np.float32)

# hfc train
Xh = ld(r"C:/EpiPrev/data/hfc_embeddings/hfc/%s/embeddings.npz" % T)
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
# z-score hfc
mu, sd = Xh.mean(0), Xh.std(0)+1e-8
Xh_z = ((Xh-mu)/sd).astype(np.float32)
y_logit = np.clip(Yh,1e-4,1-1e-4); y_logit = np.log(y_logit/(1-y_logit)).astype(np.float32)
print("hfc %s X=%s Ymean=%.3f" % (T, Xh_z.shape, Yh.mean()))

def train(X, yy, seed=0, epochs=200, h=192):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(X.shape[1],h),nn.ReLU(),nn.Dropout(0.25),
                        nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
    opt = torch.optim.Adam(net.parameters(), lr=6e-4, weight_decay=1e-5)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(yy, dtype=torch.float32, device=DEV).view(-1,1)
    L = nn.SmoothL1Loss()
    for _ in range(epochs): opt.zero_grad(); L(net(Xt),yt).backward(); opt.step()
    return net

nets = [train(Xh_z, y_logit, seed=s) for s in [0,1,2]]
def pred(X):
    Xz = ((X-mu)/sd).astype(np.float32)
    ps=[]
    for net in nets:
        net.eval()
        with torch.no_grad(): ps.append(net(torch.tensor(Xz, device=DEV)).cpu().numpy().ravel())
    return expit(np.clip(np.mean(ps,0),-30,30))

# ---- eval VRC ----
V = r"C:/EpiPrev/data/vrc_embeddings/vrc/%s/embeddings.npz" % T
if os.path.exists(V):
    Xv = ld(V)
    Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
    pv = pred(Xv)
    rho = spearmanr(Yv, pv)[0]
    r2 = 1-((Yv-pv)**2).sum()/max(((Yv-Yv.mean())**2).sum(),1e-9)
    th = np.quantile(Yv,0.9); yb=(Yv>=th).astype(int)
    try: auc = roc_auc_score(yb, pv)
    except: auc = float('nan')
    o=np.argsort(-pv); k10=max(int(len(Yv)*0.10),1)
    ef = yb[o[:k10]].mean()/max(yb.mean(),1e-9)
    print("VRC(n=%d): rho=%.4f  R2=%.4f  AUROC_top10=%.4f  EF@10=%.2f  (trivial rho=0)" % (len(Yv),rho,r2,auc,ef))
    # in-hfc sanity
    ph = pred(Xh)
    print("hfc in-sample rho=%.4f" % spearmanr(Yh, ph)[0])
    import json; json.dump({"tower":T,"VRC":{"rho":float(rho),"R2":float(r2),
        "AUROC_top10":float(auc),"EF10":float(ef)},"hfc_insample_rho":float(spearmanr(Yh,ph)[0])},
        open(r"C:/EpiPrev/results/migration_probe_vrc_v1.json","w"), ensure_ascii=False, indent=2)
    print("WROTE migration_probe_vrc_v1.json")
else:
    print("VRC embedding not ready")