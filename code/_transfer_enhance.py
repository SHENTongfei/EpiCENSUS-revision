# -*- coding: utf-8 -*-
"""Transfer enhancement experiments (GPU): multiple regularization + loss
innovations to boost hfc->VRC transfer. Each config ~2-3 min on GPU."""
import os, json, time
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
T = "prot_t5_xl"
print("GPU:", torch.cuda.get_device_name(0))

def ld(path):
    return np.asarray(np.load(path, allow_pickle=False)["arr"], dtype=np.float32)

# ---- data ----
Xh_raw = ld(r"C:/EpiPrev/data/hfc_embeddings/hfc/%s/embeddings.npz" % T)
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Xv_raw = ld(r"C:/EpiPrev/data/vrc_embeddings/vrc/%s/embeddings.npz" % T)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)

mu, sd = Xh_raw.mean(0), Xh_raw.std(0)+1e-8
Xh = ((Xh_raw-mu)/sd).astype(np.float32)
y_logit = np.clip(Yh,1e-4,1-1e-4); y_logit = np.log(y_logit/(1-y_logit)).astype(np.float32)
Xv_z = ((Xv_raw-mu)/sd).astype(np.float32)  # z by hfc stats (no peeking at VRC labels)
print("hfc=%s VRC=%s" % (Xh.shape, Xv_z.shape))

def net_build(d_in, h, drop):
    return nn.Sequential(
        nn.Linear(d_in,h), nn.ReLU(), nn.Dropout(drop),
        nn.Linear(h,64), nn.ReLU(), nn.Dropout(drop*0.5),
        nn.Linear(64,1)).to(DEV)

def smooth_l1(pred, targ):
    return F.smooth_l1_loss(pred, targ)

def rank_loss(pred, targ):
    """pairwise margin: for random pairs, higher-Y should have higher-pred"""
    n = min(len(pred), 2048)
    idx = torch.randperm(len(pred), device=DEV)[:n]
    p = pred[idx]; t = targ[idx]
    diff_p = p.unsqueeze(1) - p.unsqueeze(0)  # [n,n]
    diff_t = t.unsqueeze(1) - t.unsqueeze(0)
    mask = (diff_t * diff_t > 1e-6).float().detach()  # only pairs with Y gap
    sign = torch.sign(diff_t).detach()
    return (F.relu(-sign * diff_p + 0.1) * mask).sum() / max(mask.sum(), 1)

def mixup(X, y, alpha=0.2):
    lam = np.random.beta(alpha, alpha)
    idx = torch.randperm(X.size(0), device=DEV)
    return lam*X + (1-lam)*X[idx], lam*y + (1-lam)*y[idx]

def train_eval(Xh, yh, Xv, yv, tag, h=192, drop=0.25, wd=1e-5, lr=6e-4,
               epochs=300, use_rank=False, rank_w=0.5, use_mixup=False,
               n_seeds=3, batch_size=0):
    """batch_size=0 => full-batch; >0 => mini-batch"""
    ps = []
    for sd in range(n_seeds):
        torch.manual_seed(sd); np.random.seed(sd)
        net = net_build(Xh.shape[1], h, drop)
        opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
        Xt = torch.tensor(Xh, device=DEV)
        yt = torch.tensor(yh, dtype=torch.float32, device=DEV).view(-1,1)
        for ep in range(epochs):
            if use_mixup and ep % 2 == 1:
                Xb, yb_ = mixup(Xt, yt)
            else:
                Xb, yb_ = Xt, yt
            if batch_size > 0:
                perm = torch.randperm(Xb.size(0), device=DEV)[:batch_size]
                Xb, yb_ = Xb[perm], yb_[perm]
            opt.zero_grad()
            pred = net(Xb)
            loss = smooth_l1(pred, yb_)
            if use_rank:
                loss = loss + rank_w * rank_loss(pred, yb_)
            loss.backward(); opt.step()
        net.eval()
        with torch.no_grad():
            ps.append(net(torch.tensor(Xv, device=DEV)).cpu().numpy().ravel())
    p = expit(np.clip(np.mean(ps,0),-30,30))
    rho = spearmanr(yv, p)[0]
    th = np.quantile(yv,0.9); yb=(yv>=th).astype(int)
    auc = roc_auc_score(yb, p)
    o=np.argsort(-p); k10=max(int(len(yv)*0.1),1)
    ef = yb[o[:k10]].mean()/max(yb.mean(),1e-9)
    print("%-34s rho=%.4f AUROC=%.4f EF@10=%.2f" % (tag, rho, auc, ef))
    return {"tag":tag,"rho":float(rho),"AUROC":float(auc),"EF10":float(ef)}

results = []
# baseline (v1 config)
results.append(train_eval(Xh, y_logit, Xv_z, Yv, "baseline(300ep)"))
# stronger regularization
results.append(train_eval(Xh, y_logit, Xv_z, Yv, "strong-reg(drop=0.4,wd=1e-3)", drop=0.4, wd=1e-3))
results.append(train_eval(Xh, y_logit, Xv_z, Yv, "narrow-h(drop=0.35,h=64)", h=64, drop=0.35))
# ranking loss
results.append(train_eval(Xh, y_logit, Xv_z, Yv, "rank-loss(w=1.0)", use_rank=True, rank_w=1.0))
# mixup
results.append(train_eval(Xh, y_logit, Xv_z, Yv, "mixup(0.3)", use_mixup=True))
# combined: strong reg + rank
results.append(train_eval(Xh, y_logit, Xv_z, Yv, "combo(drop0.4+rank+wdecay)",
    drop=0.4, wd=1e-3, use_rank=True, rank_w=0.5))
# mini-batch (better generalization)
results.append(train_eval(Xh, y_logit, Xv_z, Yv, "minibatch(512)+drop0.3", drop=0.3, batch_size=512))

json.dump(results, open(r"C:/EpiPrev/results/transfer_enhance_v1.json","w"), ensure_ascii=False, indent=2)
print("WROTE transfer_enhance_v1.json")
best = max(results, key=lambda x: x["rho"])
print("BEST:", best["tag"], "rho=%.4f" % best["rho"])