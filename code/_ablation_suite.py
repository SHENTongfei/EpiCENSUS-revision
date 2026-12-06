# -*- coding: utf-8 -*-
"""Formal ablation suite (binary protocol, identical splits rng=42).
Configs: 6 single-tower, 6 drop-one-tower, full, -bio, -rank_loss,
-domain-invariant-selection, no-pretrain(scratch). 3 seeds each.
Eval: VRC/MyImm 20%FT -> 80% held. Metrics: AUROC/MCC/rho (mean+-std)."""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
DIM = {"prot_t5_xl":1024,"esm2_650M":1280,"esm2_150M":640,"esm2_35M":480,"ankh_base":768,"esm2_3B":2560}
t0 = time.time()

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)

def load_towers(base):
    return {t: zsc(ld(os.path.join(base, t, "embeddings.npz"))) for t in TOWERS}

print("loading towers...", flush=True)
Th = load_towers(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Tv = load_towers(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Tm = load_towers(r"C:/EpiPrev/data/myimm_embeddings/myimm")

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)
rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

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
d=np.load(r"C:/EpiPrev/data/myimm_sub15k.npz",allow_pickle=False); seqs_m=[str(s) for s in d["seqs"]]
Fh=bio_feat(seqs_h); Fv=bio_feat(seqs_v); Fm=bio_feat(seqs_m)
shift=np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb=shift<=np.quantile(shift,0.90)   # domain-invariant 27 dims
print("bio dims: full=%d invariant=%d" % (Fh.shape[1], kb.sum()), flush=True)

def stack(towers_sel, bio_mode, Tt):
    """bio_mode: 'inv' (27 sel), 'none', 'all' (30)"""
    X = np.concatenate([Tt[t] for t in towers_sel], 1).astype(np.float32)
    if bio_mode == "inv":  X = np.concatenate([X, (Fh if Tt is Th else (Fv if Tt is Tv else Fm))[:, kb]], 1)
    elif bio_mode == "all": X = np.concatenate([X, (Fh if Tt is Th else (Fv if Tt is Tv else Fm))], 1)
    return X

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

def train_bin(net, X, y, epochs=250, lr=5e-4):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:4096]
        loss = F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()

def ft_bin(net, X, y, epochs=100, lr=1e-4, rank_w=0.5):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); opt.zero_grad()
        pred = net(Xt)
        loss = F.binary_cross_entropy_with_logits(pred, yt)
        if rank_w > 0: loss = loss + rank_w*rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()

def predict(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

def metrics_only(y_bin, y_reg, p):
    a = float(roc_auc_score(y_bin.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    mcc = max(float(matthews_corrcoef(y_bin.astype(int),(p>=t).astype(int))) for t in ths)
    r = float(spearmanr(y_reg, p)[0])
    return a, mcc, r

SEEDS = [0,1,2]
def run_config(tag, towers_sel, bio_mode="inv", rank_w=0.5, pretrain=True):
    Xh_s = stack(towers_sel, bio_mode, Th); Xv_s = stack(towers_sel, bio_mode, Tv); Xm_s = stack(towers_sel, bio_mode, Tm)
    out = {"tag": tag, "VRC": [], "MyImm": []}
    for sd in SEEDS:
        torch.manual_seed(sd)
        nets = []
        for _ in range(3):
            net = build_net(Xh_s.shape[1])
            if pretrain: train_bin(net, Xh_s, Bh)
            nets.append(net)
        for ext, X_s, B_c, Y_c, fi, ti in [("VRC",Xv_s,Bv,Yv,ft_idx_v,test_idx_v),
                                            ("MyImm",Xm_s,Bm,Ym,ft_idx_m,test_idx_m)]:
            ps = []
            for net in nets:
                nft = build_net(X_s.shape[1]); nft.load_state_dict(net.state_dict())
                ft_bin(nft, X_s[fi], B_c[fi], rank_w=rank_w)
                ps.append(predict(nft, X_s[ti]))
            p = np.mean(ps, 0)
            out[ext].append(metrics_only(B_c[ti], Y_c[ti], p))
    for ext in ["VRC","MyImm"]:
        arr = np.array(out[ext])
        out[ext] = {"AUROC": [float(arr[:,0].mean()), float(arr[:,0].std())],
                    "MCC":   [float(arr[:,1].mean()), float(arr[:,1].std())],
                    "rho":   [float(arr[:,2].mean()), float(arr[:,2].std())]}
    print("%-28s VRC %.4f+-%.4f | MyImm %.4f+-%.4f  (%.1f min)" %
          (tag, out["VRC"]["AUROC"][0], out["VRC"]["AUROC"][1],
           out["MyImm"]["AUROC"][0], out["MyImm"]["AUROC"][1], (time.time()-t0)/60), flush=True)
    return out

results = {}
print("== FULL champion (reproduce) ==", flush=True)
results["full_6tower"] = run_config("full_6tower", TOWERS)
print("== single-tower ==", flush=True)
for t in TOWERS:
    results["single_"+t] = run_config("single_"+t, [t])
print("== drop-one-tower ==", flush=True)
for t in TOWERS:
    results["drop_"+t] = run_config("drop_"+t, [x for x in TOWERS if x != t])
print("== component ablations ==", flush=True)
results["full_nobio"]   = run_config("full_nobio", TOWERS, bio_mode="none")
results["full_allbio"]  = run_config("full_allbio", TOWERS, bio_mode="all")
results["full_norank"]  = run_config("full_norank", TOWERS, rank_w=0)
results["scratch_no_pretrain"] = run_config("scratch_no_pretrain", TOWERS, pretrain=False)

json.dump(results, open(r"C:/EpiPrev/results/ablation_suite.json", "w"), indent=1)
print("\nWROTE ablation_suite.json  (%.1f min)" % ((time.time()-t0)/60))
