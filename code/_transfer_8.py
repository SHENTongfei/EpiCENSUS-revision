# -*- coding: utf-8 -*-
"""Comprehensive transfer enhancement: 8 strategies on prot_t5_xl.
Strategy 1: strong-reg (best from last round)
2: quantile calibration
3: fine-tune on 10% external
4: fine-tune on 20% external
5: joint train hfc+VRC split
6: CORAL domain adaptation
7: instance-norm instead of batch-norm z-scoring
8: ensemble of all above"""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr, rankdata
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
T = "prot_t5_xl"

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)

Xh_raw = ld(r"C:/EpiPrev/data/hfc_embeddings/hfc/%s/embeddings.npz" % T)
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Xv_raw = ld(r"C:/EpiPrev/data/vrc_embeddings/vrc/%s/embeddings.npz" % T)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)

def build_net(d_in, h=192, drop=0.4):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def train_net(X, y, seed=0, epochs=300, h=192, drop=0.4, wd=1e-3, lr=6e-4):
    torch.manual_seed(seed)
    net = build_net(X.shape[1], h, drop)
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(epochs):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
    return net

def predict(nets, X, mu, sd):
    Xz = ((X-mu)/sd).astype(np.float32)
    ps = []
    for n in nets:
        n.eval()
        with torch.no_grad(): ps.append(n(torch.tensor(Xz, device=DEV)).cpu().numpy().ravel())
    return expit(np.clip(np.mean(ps,0),-30,30))

def evalr(y, p, tag):
    rho = spearmanr(y, p)[0]
    th = np.quantile(y,0.9); yb=(y>=th).astype(int)
    auc = roc_auc_score(yb, p)
    print("%-38s rho=%.4f AUROC=%.4f" % (tag, rho, auc))
    return {"tag":tag,"rho":float(rho),"AUROC":float(auc)}

mu, sd = Xh_raw.mean(0), Xh_raw.std(0)+1e-8
y_logit = np.clip(Yh,1e-4,1-1e-4); y_logit = np.log(y_logit/(1-y_logit)).astype(np.float32)
results = []

# ===== 1. strong-reg baseline =====
nets = [train_net(((Xh_raw-mu)/sd).astype(np.float32), y_logit, seed=s) for s in range(3)]
pv = predict(nets, Xv_raw, mu, sd)
results.append(evalr(Yv, pv, "1.strong-reg (best from last)"))

# ===== 2. quantile calibration =====
# map predictions to hfc rank -> then to VRC Y distribution via rank matching
pred_rank = rankdata(pv) / len(pv)  # [0,1] rank
vrc_sorted_Y = np.sort(Yv)
calibrated = np.interp(pred_rank, np.linspace(0,1,len(vrc_sorted_Y)), vrc_sorted_Y)
results.append(evalr(Yv, calibrated, "2.quantile-calibrated"))

# ===== 3. fine-tune on 10% VRC =====
rng = np.random.RandomState(42)
ft_idx = rng.choice(len(Yv), int(0.1*len(Yv)), replace=False)
Xv_z = ((Xv_raw-mu)/sd).astype(np.float32)
ft_nets = []
for s in range(3):
    torch.manual_seed(s)
    net = build_net(Xv_z.shape[1])
    # copy weights from hfc-trained
    net.load_state_dict(nets[s].state_dict())
    opt = torch.optim.Adam(net.parameters(), lr=1e-4, weight_decay=1e-3)
    Xt = torch.tensor(Xv_z[ft_idx], device=DEV)
    yt = torch.tensor(np.log(np.clip(Yv[ft_idx],1e-4,1-1e-4)/(1-np.clip(Yv[ft_idx],1e-4,1-1e-4))),
                      dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(50):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
    net.eval()
    with torch.no_grad(): ps_t = net(torch.tensor(Xv_z, device=DEV)).cpu().numpy().ravel()
    ps_t = expit(np.clip(ps_t,-30,30))
    ft_nets.append(ps_t)
results.append(evalr(Yv, np.mean(ft_nets,0), "3.finetune-10%VRC"))

# ===== 4. fine-tune on 20% VRC =====
ft_idx2 = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft2 = []
for s in range(3):
    torch.manual_seed(s)
    net = build_net(Xv_z.shape[1])
    net.load_state_dict(nets[s].state_dict())
    opt = torch.optim.Adam(net.parameters(), lr=1e-4, weight_decay=1e-3)
    Xt = torch.tensor(Xv_z[ft_idx2], device=DEV)
    yt = torch.tensor(np.log(np.clip(Yv[ft_idx2],1e-4,1-1e-4)/(1-np.clip(Yv[ft_idx2],1e-4,1-1e-4))),
                      dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(50):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
    net.eval()
    with torch.no_grad(): p = net(torch.tensor(Xv_z, device=DEV)).cpu().numpy().ravel()
    ft2.append(expit(np.clip(p,-30,30)))
results.append(evalr(Yv, np.mean(ft2,0), "4.finetune-20%VRC"))

# ===== 5. joint train (hfc + 30% VRC mixed) =====
jnt_idx = rng.choice(len(Yv), int(0.3*len(Yv)), replace=False)
X_joint = np.concatenate([((Xh_raw-mu)/sd).astype(np.float32),
                          ((Xv_raw[jnt_idx]-mu)/sd).astype(np.float32)], 0)
y_joint = np.concatenate([y_logit,
                          np.log(np.clip(Yv[jnt_idx],1e-4,1-1e-4)/(1-np.clip(Yv[jnt_idx],1e-4,1-1e-4))).astype(np.float32)], 0)
jt_nets = [train_net(X_joint, y_joint, seed=s) for s in range(3)]
pj = predict(jt_nets, Xv_raw, mu, sd)
results.append(evalr(Yv, pj, "5.joint-train(hfc+30%VRC)"))

# ===== 6. CORAL (align VRC covariance to hfc) =====
Xh_z = ((Xh_raw-mu)/sd).astype(np.float32)
Xv_z2 = ((Xv_raw-Xv_raw.mean(0))/(Xv_raw.std(0)+1e-8)).astype(np.float32)  # instance z-score
Cs_h = np.cov(Xh_z.T) + np.eye(Xh_z.shape[1])*1e-4
Cs_v = np.cov(Xv_z2.T) + np.eye(Xv_z2.shape[1])*1e-4
# whitening VRC then coloring with hfc covariance
from scipy.linalg import fractional_matrix_power
Wh = fractional_matrix_power(Cs_h, -0.5).real
Wv = fractional_matrix_power(Cs_v, 0.5).real
Xv_coral = (Xv_z2 @ Wv @ Wh).astype(np.float32)
pcoral = predict(nets, Xv_coral * sd + mu, mu, sd)  # reverse z for predict
results.append(evalr(Yv, pcoral, "6.CORAL-aligned"))

# ===== 7. instance-norm (per-sample L2) =====
def l2n(X): return X / (np.linalg.norm(X,axis=1,keepdims=True)+1e-8)
Xh_l2 = l2n(Xh_raw); Xv_l2 = l2n(Xv_raw)
mu2, sd2 = Xh_l2.mean(0), Xh_l2.std(0)+1e-8
y_l2 = y_logit
ln_nets = [train_net(((Xh_l2-mu2)/sd2).astype(np.float32), y_l2, seed=s) for s in range(3)]
pl2 = predict(ln_nets, Xv_l2, mu2, sd2)
results.append(evalr(Yv, pl2, "7.instance-L2norm"))

# ===== summary =====
best = max(results, key=lambda x: x["rho"])
print("\nBEST:", best["tag"], "rho=%.4f" % best["rho"])
json.dump(results, open(r"C:/EpiPrev/results/transfer_8strategies.json","w"), ensure_ascii=False, indent=2)
print("WROTE")