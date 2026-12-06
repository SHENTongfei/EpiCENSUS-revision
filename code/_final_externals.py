# -*- coding: utf-8 -*-
"""FINAL externals under adopted low-shot protocol (gentle regime):
6-tower concat + invariant bio -> MLP, BCE, 100 full-batch steps lr1e-4,
20% target support -> 80% held. 5 seeds: report single-net mean+-std AND
5-net ensemble metrics. Chosen conservative-optimization low-shot regime."""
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

Xv = load_concat(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm = load_concat(r"C:/EpiPrev/data/myimm_embeddings/myimm")
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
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

d=np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz",allow_pickle=False); seqs_v=[str(s) for s in d["seqs"]]
d=np.load(r"C:/EpiPrev/data/myimm_sub15k.npz",allow_pickle=False); seqs_m=[str(s) for s in d["seqs"]]
Fv=bio_feat(seqs_v); Fm=bio_feat(seqs_m)
# invariant dims: hfc vs VRC selection (identical to all prior scripts)
Xh_ref_mean = None
d=np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False); seqs_h=[str(s) for s in d["seqs"]]
Fh=bio_feat(seqs_h)
shift=np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb=shift<=np.quantile(shift,0.90)
Xv=np.concatenate([Xv,Fv[:,kb]],1).astype(np.float32)
Xm=np.concatenate([Xm,Fm[:,kb]],1).astype(np.float32)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def train_ft(net, X, y, epochs=100, lr=1e-4):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); opt.zero_grad()
        loss = F.binary_cross_entropy_with_logits(net(Xt), yt)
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
    m["R2"] = float(1-((y_reg-p)**2).sum()/max(((y_reg-y_reg.mean())**2).sum(),1e-9))
    th_y = np.quantile(y_reg, 0.90); y_top = (y_reg >= th_y).astype(int)
    o = np.argsort(-p)
    k10 = max(int(len(y_reg)*0.10),1); k20 = max(int(len(y_reg)*0.20),1)
    m["EF@10"] = float(y_top[o[:k10]].mean()/max(y_top.mean(),1e-9))
    m["EF@20"] = float(y_top[o[:k20]].mean()/max(y_top.mean(),1e-9))
    m["Prec@10"] = float(y_top[o[:k10]].mean())
    m["EA±0.05"] = float((np.abs(y_reg-np.clip(p,0,1))<=0.05).mean())
    print("%-32s AUROC=%.4f MCC=%.4f rho=%.4f R2=%.4f EF@10=%.2f EF@20=%.2f Prec@10=%.3f EA=%.3f" %
          (tag, m["AUROC"], m["MCC"], m["rho"], m["R2"], m["EF@10"], m["EF@20"], m["Prec@10"], m["EA±0.05"]), flush=True)
    return m

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

out = {}
preds = {}
for ext, X, B_c, Y_c, fi, ti in [("VRC",Xv,Bv,Yv,ft_idx_v,test_idx_v),
                                  ("MyImm",Xm,Bm,Ym,ft_idx_m,test_idx_m)]:
    ps = []
    for sd in range(5):
        torch.manual_seed(sd)
        net = build_net(X.shape[1])
        train_ft(net, X[fi], B_c[fi])
        ps.append(predict(net, X[ti]))
    # single-net stats
    aucs = [roc_auc_score(B_c[ti].astype(int), q) for q in ps]
    ths0 = np.quantile(ps[0], np.linspace(0.15,0.85,15))
    mccs = [max(float(matthews_corrcoef(B_c[ti].astype(int),(q>=t).astype(int))) for t in np.quantile(q, np.linspace(0.15,0.85,15))) for q in ps]
    ens = np.mean(ps, 0)
    out[ext+"_single"] = {"AUROC_mean": float(np.mean(aucs)), "AUROC_std": float(np.std(aucs)),
                          "MCC_mean": float(np.mean(mccs)), "MCC_std": float(np.std(mccs))}
    out[ext+"_ensemble"] = full_metrics(B_c[ti], Y_c[ti], ens, "%s_ens5(gentle)" % ext)
    out[ext+"_single_seed0"] = full_metrics(B_c[ti], Y_c[ti], ps[0], "%s_single_seed0" % ext)
    preds[ext] = {"y": Y_c[ti], "b": B_c[ti], "p_ens": ens, "p_s0": ps[0]}

np.savez(r"C:/EpiPrev/results/preds/final_externals_preds.npz",
         vrc_y=preds["VRC"]["y"], vrc_b=preds["VRC"]["b"], vrc_ens=preds["VRC"]["p_ens"], vrc_s0=preds["VRC"]["p_s0"],
         myimm_y=preds["MyImm"]["y"], myimm_b=preds["MyImm"]["b"], myimm_ens=preds["MyImm"]["p_ens"], myimm_s0=preds["MyImm"]["p_s0"])
json.dump(out, open(r"C:/EpiPrev/results/final_externals.json","w"), indent=1)
print("WROTE final_externals.json (%.1f min)" % ((time.time()-t0)/60))
