# -*- coding: utf-8 -*-
"""Protocol decision: scratch-20% vs pretrain+FT vs scratch variants.
If scratch robustly beats pretrain+FT -> scratch becomes main external protocol.
5 seeds, full_metrics incl EF, both externals."""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
t0 = time.time()

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def load_concat(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

Xh = load_concat(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_concat(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm = load_concat(r"C:/EpiPrev/data/myimm_embeddings/myimm")
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)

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
kb=shift<=np.quantile(shift,0.90)
Xh=np.concatenate([Xh,Fh[:,kb]],1).astype(np.float32)
Xv=np.concatenate([Xv,Fv[:,kb]],1).astype(np.float32)
Xm=np.concatenate([Xm,Fm[:,kb]],1).astype(np.float32)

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

def train_bin(net, X, y, epochs=250, lr=5e-4, bs=4096):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        loss = F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()

def train_ft(net, X, y, epochs=100, lr=1e-4, rank_w=0.5):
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

def full_metrics(y_bin, y_reg, p, tag):
    m = {"tag": tag}
    m["AUROC"] = float(roc_auc_score(y_bin.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    m["MCC"] = max(float(matthews_corrcoef(y_bin.astype(int),(p>=t).astype(int))) for t in ths)
    m["rho"] = float(spearmanr(y_reg, p)[0])
    th_y = np.quantile(y_reg, 0.90); y_top = (y_reg >= th_y).astype(int)
    o = np.argsort(-p)
    k10 = max(int(len(y_reg)*0.10),1); k20 = max(int(len(y_reg)*0.20),1)
    m["EF@10"] = float(y_top[o[:k10]].mean()/max(y_top.mean(),1e-9))
    m["EF@20"] = float(y_top[o[:k20]].mean()/max(y_top.mean(),1e-9))
    m["Prec@10"] = float(y_top[o[:k10]].mean())
    print("%-34s AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f EF@20=%.2f Prec@10=%.3f" %
          (tag, m["AUROC"], m["MCC"], m["rho"], m["EF@10"], m["EF@20"], m["Prec@10"]), flush=True)
    return m

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)
ft30_idx_v = rng.choice(len(Yv), int(0.3*len(Yv)), replace=False)
ft30_idx_m = rng.choice(len(Ym), int(0.3*len(Ym)), replace=False)
test30_idx_v = np.setdiff1d(np.arange(len(Yv)), ft30_idx_v)
test30_idx_m = np.setdiff1d(np.arange(len(Ym)), ft30_idx_m)

SEEDS = [0,1,2,3,4]
def run_proto(tag, pretrain, ft_lr, rank_w=0.5, use30=False):
    if use30:
        pairs = [("VRC",Xv,Bv,Yv,ft30_idx_v,test30_idx_v),("MyImm",Xm,Bm,Ym,ft30_idx_m,test30_idx_m)]
    else:
        pairs = [("VRC",Xv,Bv,Yv,ft_idx_v,test_idx_v),("MyImm",Xm,Bm,Ym,ft_idx_m,test_idx_m)]
    outs = {"VRC":[], "MyImm":[]}
    for sd in SEEDS:
        torch.manual_seed(sd)
        nets = []
        for _ in range(3):
            net = build_net(Xh.shape[1])
            if pretrain: train_bin(net, Xh, Bh)
            nets.append(net)
        for ext, X, B_c, Y_c, fi, ti in pairs:
            ps = []
            for net in nets:
                nft = build_net(X.shape[1]); nft.load_state_dict(net.state_dict())
                train_ft(nft, X[fi], B_c[fi], lr=ft_lr, rank_w=rank_w)
                ps.append(predict(nft, X[ti]))
            outs[ext].append(np.mean(ps,0))
    res = {}
    for ext in outs:
        arr = np.array([full_metrics({"VRC":Bv,"MyImm":Bm}[ext][{"VRC":test_idx_v if not use30 else test30_idx_v,
                                                            "MyImm":test_idx_m if not use30 else test30_idx_m}[ext]].astype(int),
                                     {"VRC":Yv,"MyImm":Ym}[ext][{"VRC":test_idx_v if not use30 else test30_idx_v,
                                                            "MyImm":test_idx_m if not use30 else test30_idx_m}[ext]],
                                     outs[ext][0], "%s_%s"%(tag,ext)) for _ in [0]])
        # aggregate AUROC across seeds properly: metric per seed then mean
        aucs=[]; mccs=[]
        B_t = {"VRC":Bv,"MyImm":Bm}[ext]; Y_t={"VRC":Yv,"MyImm":Ym}[ext]
        ti = {"VRC":test30_idx_v if use30 else test_idx_v, "MyImm":test30_idx_m if use30 else test_idx_m}[ext]
        for p in outs[ext]:
            a = float(roc_auc_score(B_t[ti].astype(int), p))
            ths = np.quantile(p, np.linspace(0.15,0.85,15))
            mcc = max(float(matthews_corrcoef(B_t[ti].astype(int),(p>=t).astype(int))) for t in ths)
            aucs.append(a); mccs.append(mcc)
        res[ext] = {"AUROC_mean":float(np.mean(aucs)),"AUROC_std":float(np.std(aucs)),
                    "MCC_mean":float(np.mean(mccs)),"MCC_std":float(np.std(mccs)),
                    "pred_seed0":outs[ext][0].tolist()}
    print(">>> %s  VRC %.4f+-%.4f  MyImm %.4f+-%.4f  (%.1f min)" %
          (tag, res["VRC"]["AUROC_mean"], res["VRC"]["AUROC_std"],
           res["MyImm"]["AUROC_mean"], res["MyImm"]["AUROC_std"], (time.time()-t0)/60), flush=True)
    return res

results = {}
results["scratch20_rank"]    = run_proto("scratch20_rank",    pretrain=False, ft_lr=1e-4, rank_w=0.5)
results["pretrainft_lr1e4"]  = run_proto("pretrainft_lr1e4",  pretrain=True,  ft_lr=1e-4, rank_w=0.5)
results["pretrainft_lr1e3"]  = run_proto("pretrainft_lr1e3",  pretrain=True,  ft_lr=1e-3, rank_w=0.5)
results["scratch20_norank"]  = run_proto("scratch20_norank",  pretrain=False, ft_lr=1e-4, rank_w=0)
results["scratch30_rank"]    = run_proto("scratch30_rank",    pretrain=False, ft_lr=1e-4, rank_w=0.5, use30=True)

json.dump(results, open(r"C:/EpiPrev/results/protocol_decision.json","w"), indent=1)
print("WROTE protocol_decision.json (%.1f min)" % ((time.time()-t0)/60))
