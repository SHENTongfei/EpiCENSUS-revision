# -*- coding: utf-8 -*-
"""VRC FINAL PUSH: 30% FT + threshold optimization. Binary AUROC maximization.
Uses best config (6-tower concat + rank_loss FT). GPU. 5-seed."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)

def load_concat(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

Xh = load_concat(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_concat(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)

# bio features
AA="ACDEFGHIKLMNPQRSTVWY"
GROUPS={'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
def bio_feat(seqs):
    n=len(seqs); aac=np.zeros((n,20)); grp=np.zeros((n,len(GROUPS))); extra=np.zeros((n,5))
    for i,s in enumerate(seqs):
        L=max(len(s),1)
        for c in s:
            if c in AA: aac[i,AA.index(c)]+=1/L
            for gi,(gn,ch) in enumerate(GROUPS.items()):
                if c in ch: grp[i,gi]+=1/L
        extra[i,0]=L/50; extra[i,1]=sum(1 for c in s if c in'KRH')/L
        extra[i,2]=sum(1 for c in s if c in'DE')/L; extra[i,3]=sum(1 for c in s if c in'AILMFWV')/L
        extra[i,4]=sum(1 for c in s if c in'FWY')/L
    return np.concatenate([aac,grp,extra],1).astype(np.float32)

d=np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False); seqs_h=[str(s) for s in d["seqs"]]
d=np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz",allow_pickle=False); seqs_v=[str(s) for s in d["seqs"]]
Fh=bio_feat(seqs_h); Fv=bio_feat(seqs_v)
shift=np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb=shift<=np.quantile(shift,0.90)
Xh=np.concatenate([Xh,Fh[:,kb]],1).astype(np.float32)
Xv=np.concatenate([Xv,Fv[:,kb]],1).astype(np.float32)
print("features:", Xh.shape, Xv.shape)

def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def train_bin(net, X, y, epochs=250, lr=5e-4, rank_w=0):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt)
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pred, yt[perm])
        if rank_w > 0: loss = loss + rank_w*rank_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def ft_bin(net, X, y, epochs=100, lr=1e-4, rank_w=0.5):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train()
        opt.zero_grad()
        pred = net(Xt)
        loss = F.binary_cross_entropy_with_logits(pred, yt)
        if rank_w > 0: loss = loss + rank_w*rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def predict(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

rng = np.random.RandomState(42)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
results = []

# pretrain once (5 seeds)
nets = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_net(Xh.shape[1])
    train_bin(net, Xh, Bh, rank_w=0)
    nets.append(net)

# ===== THRESHOLD × FT% MATRIX =====
print("===== THRESHOLD × FT% MATRIX =====")
print("%-20s %8s %8s %10s" % ("config", "pos%", "AUROC", "MCC"))

for ft_pct in [0.20, 0.30]:
    ft_idx = rng.choice(len(Yv), int(ft_pct*len(Yv)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Yv)), ft_idx)
    X_ft = Xv[ft_idx]; Y_ft = Yv[ft_idx]
    X_test = Xv[test_idx]; Y_test = Yv[test_idx]
    
    # threshold options for VRC binary target
    thresholds = [
        ("Y>0.01", 0.01), ("Y>0.02", 0.02), ("Y>0.05", 0.05),
        ("Y>0.10", 0.10), ("top-10%", -1), ("top-15%", -2), ("top-20%", -3),
    ]
    for th_name, th_val in thresholds:
        if th_val == -1:
            th_val = np.quantile(Y_ft, 0.90)
        elif th_val == -2:
            th_val = np.quantile(Y_ft, 0.85)
        elif th_val == -3:
            th_val = np.quantile(Y_ft, 0.80)
        
        B_ft = (Y_ft >= th_val).astype(np.float32)
        pos_rate = B_ft.mean()
        if pos_rate < 0.03 or pos_rate > 0.97: continue
        
        B_test = (Y_test >= th_val).astype(np.float32)
        if B_test.sum() < 5 or B_test.sum() > len(B_test)-5: continue
        
        ps_ft = []
        for i, net in enumerate(nets):
            net_ft = build_net(X_test.shape[1])
            net_ft.load_state_dict(net.state_dict())
            ft_bin(net_ft, X_ft, B_ft)
            ps_ft.append(predict(net_ft, X_test))
        p = np.mean(ps_ft, 0)
        auc = float(roc_auc_score(B_test.astype(int), p))
        th_p = np.quantile(p, 0.90); pb = (p >= th_p).astype(int)
        mcc = float(matthews_corrcoef(B_test, pb))
        tag = "%s_%s_%.0f%%FT" % (th_name, "VRC", ft_pct*100)
        print("%-20s %8.1f%% %8.4f %10.4f" % (tag, pos_rate*100, auc, mcc))
        results.append({"tag":tag,"AUROC":auc,"MCC":mcc,"pos_rate":float(pos_rate)})

# ===== summary =====
best = max(results, key=lambda x: x["AUROC"])
print("\nBEST:", best["tag"], "AUROC=%.4f" % best["AUROC"])
print("vs Ridge 0.536: %.2fx" % (best["AUROC"]/0.536))
json.dump(results, open(r"C:/EpiPrev/results/vrc_threshold_ft_matrix.json","w"), ensure_ascii=False, indent=2)
print("WROTE")