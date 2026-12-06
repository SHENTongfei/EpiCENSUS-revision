# -*- coding: utf-8 -*-
"""Ablation suite on CORRECTED VRC2 (replaces DNA-era VRC ablation column).
Configs: full_p3, single x6, drop x6, nobio, allbio, plus_rank, scratch,
naive_pretrain. 3 seeds. VRC 20%->80% held."""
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
AA20 = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
t0 = time.time()

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def load_towers(base):
    return {t: zsc(ld(os.path.join(base, t, "embeddings.npz"))) for t in TOWERS}
def bio27(seqs_):
    n=len(seqs_); aac=np.zeros((n,20)); grp=np.zeros((n,len(GROUPS))); extra=np.zeros((n,5))
    for i,s in enumerate(seqs_):
        L=max(len(s),1)
        for c in s:
            if c in AA20: aac[i,AA20.index(c)]+=1/L
            for gi,(gn,ch) in enumerate(GROUPS.items()):
                if c in ch: grp[i,gi]+=1/L
        extra[i,0]=L/50; extra[i,1]=sum(1 for c in s if c in'KRH')/L
        extra[i,2]=sum(1 for c in s if c in'DE')/L; extra[i,3]=sum(1 for c in s if c in'AILMFWV')/L
        extra[i,4]=sum(1 for c in s if c in'FWY')/L
    return np.concatenate([aac,grp,extra],1).astype(np.float32)

Th = load_towers(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Tv = load_towers(r"C:/EpiPrev/data/vrc2_embeddings/vrc2")
dh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs_h = [str(s) for s in dh["seqs"]]
Yh = dh["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
Fh = bio27(seqs_h)
d = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)
seqs_v = [str(s) for s in d["seqs"]]
Yv = d["Y"].astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Fv = bio27(seqs_v)
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)

def stack(towers_sel, bio_mode, Tt, F):
    X = np.concatenate([Tt[t] for t in towers_sel], 1).astype(np.float32)
    if bio_mode == "inv": X = np.concatenate([X, F[:, kb]], 1)
    elif bio_mode == "all": X = np.concatenate([X, F], 1)
    return X

class Net(nn.Module):
    def __init__(self, d_in, h=256, drop=0.35):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                                 nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                                 nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
    def forward(self, x): return self.net(x)
def make_opt(net, lr, epochs):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    return opt, sched
def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)
def train_pre(net, X, y, epochs=250, lr=5e-4, bs=4096, rank_w=0):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        pred = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pred, yt[perm])
        if rank_w > 0: loss = loss + rank_w*rank_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
def shrink_perturb(net, lam=0.7, sigma=0.05):
    with torch.no_grad():
        for p in net.parameters():
            p.mul_(lam).add_(torch.randn_like(p)*sigma)
def train_ft(net, X, y, epochs=100, lr=1e-4, rank_w=0):
    opt, sched = make_opt(net, lr, epochs)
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

rng = np.random.RandomState(42)
fi = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ti = np.setdiff1d(np.arange(len(Yv)), fi)
Xh_f = stack(TOWERS, "inv", Th, Fh)

def run(tag, towers_sel, bio_mode="inv", rank_w=0, mode="p3"):
    Xh_a = stack(towers_sel, bio_mode, Th, Fh)
    Xv_a = stack(towers_sel, bio_mode, Tv, Fv)
    aucs, mccs, rhos = [], [], []
    for sd in range(3):
        torch.manual_seed(sd)
        net = Net(Xh_a.shape[1])
        if mode == "p3":
            train_pre(net, Xh_a, Bh); shrink_perturb(net); train_ft(net, Xv_a[fi], Bv[fi], rank_w=rank_w)
        elif mode == "scratch":
            train_ft(net, Xv_a[fi], Bv[fi], rank_w=rank_w)
        elif mode == "naive_pretrain":
            train_pre(net, Xh_a, Bh); train_ft(net, Xv_a[fi], Bv[fi], rank_w=rank_w)
        p = predict(net, Xv_a[ti])
        aucs.append(roc_auc_score(Bv[ti].astype(int), p))
        ths = np.quantile(p, np.linspace(0.15,0.85,15))
        mccs.append(max(float(matthews_corrcoef(Bv[ti].astype(int),(p>=t).astype(int))) for t in ths))
        rhos.append(float(spearmanr(Yv[ti], p)[0]))
    r = {"AUROC": [float(np.mean(aucs)), float(np.std(aucs))],
         "MCC": [float(np.mean(mccs)), float(np.std(mccs))],
         "rho": [float(np.mean(rhos)), float(np.std(rhos))]}
    print("%-24s VRC2 %.4f+-%.4f (%.1f min)" % (tag, r["AUROC"][0], r["AUROC"][1], (time.time()-t0)/60), flush=True)
    return {"VRC": r}

abl = {}
abl["full_p3"] = run("full_p3", TOWERS)
for t in TOWERS:
    abl["single_"+t] = run("single_"+t, [t])
for t in TOWERS:
    abl["drop_"+t] = run("drop_"+t, [x for x in TOWERS if x != t])
abl["full_nobio"] = run("full_nobio", TOWERS, bio_mode="none")
abl["full_allbio"] = run("full_allbio", TOWERS, bio_mode="all")
abl["plus_rank"] = run("plus_rank", TOWERS, rank_w=0.5)
abl["minus_pretrain_scratch"] = run("scratch", TOWERS, mode="scratch")
abl["naive_pretrain_no_sp"] = run("naive_pretrain", TOWERS, mode="naive_pretrain")
json.dump(abl, open(r"C:/EpiPrev/results/ablation_vrc2.json", "w"), indent=1)
print("WROTE ablation_vrc2.json (%.1f min)" % ((time.time()-t0)/60))
