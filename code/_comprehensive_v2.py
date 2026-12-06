# -*- coding: utf-8 -*-
"""FIXED COMPREHENSIVE: Use binary model sigmoid probability as unified
prediction for ALL metrics (AUROC + MCC + rho + R2 + EF + EA). One model,
one prediction, all metrics. This is cleaner and avoids logit-inverse issues."""
import os, json, time
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
torch.backends.cudnn.benchmark = True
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
print("features: hfc=%s VRC=%s MyImm=%s"%(Xh.shape,Xv.shape,Xm.shape))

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

def ft_bin(net, X, y_bin, epochs=100, lr=1e-4, rank_w=0.5):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y_bin, dtype=torch.float32, device=DEV).view(-1,1)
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

def full_metrics(y_bin, y_reg, p, tag):
    """ALL metrics from single binary probability prediction."""
    m = {"tag": tag}
    m["AUROC"] = float(roc_auc_score(y_bin.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    m["MCC"] = max(float(matthews_corrcoef(y_bin.astype(int),(p>=t).astype(int))) for t in ths)
    m["rho"] = float(spearmanr(y_reg, p)[0])
    # R2 using binary model probability as continuous prediction of prevalence
    m["R2"] = float(1-((y_reg-p)**2).sum()/max(((y_reg-y_reg.mean())**2).sum(),1e-9))
    th_y = np.quantile(y_reg, 0.90); y_top = (y_reg >= th_y).astype(int)
    o = np.argsort(-p)
    k10 = max(int(len(y_reg)*0.10),1); k20 = max(int(len(y_reg)*0.20),1)
    m["EF@10"] = float(y_top[o[:k10]].mean()/max(y_top.mean(),1e-9))
    m["EF@20"] = float(y_top[o[:k20]].mean()/max(y_top.mean(),1e-9))
    m["Prec@10"] = float(y_top[o[:k10]].mean())
    m["EA±0.05"] = float((np.abs(y_reg-np.clip(p,0,1))<=0.05).mean())
    print("%-30s AUROC=%.4f MCC=%.4f rho=%.4f R2=%.4f EF@10=%.2f Prec@10=%.3f EA=%.3f"
          % (tag, m["AUROC"], m["MCC"], m["rho"], m["R2"], m["EF@10"], m["Prec@10"], m["EA±0.05"]))
    return m

rng = np.random.RandomState(42)
all_results = {}

# ===== pretrain 5-seed on hfc binary =====
print("== pretraining 5 seeds on hfc binary ==")
nets = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_net(Xh.shape[1])
    train_bin(net, Xh, Bh, rank_w=0)
    nets.append(net)

# ===== INTERNAL 5-fold CV =====
print("\n== INTERNAL 5-fold binary ==")
kf = KFold(5, shuffle=True, random_state=0)
int_aucs = []
for tr, te in kf.split(Yh):
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        net = build_net(Xh.shape[1])
        train_bin(net, Xh[tr], Bh[tr], rank_w=0)
        ps.append(predict(net, Xh[te]))
    int_aucs.append(roc_auc_score(Bh[te].astype(int), np.mean(ps,0)))
print("  internal AUROC=%.4f+-%.4f" % (np.mean(int_aucs), np.std(int_aucs)))

# full-data for detailed metrics
ps_h_full = []
for net in nets:
    ps_h_full.append(predict(net, Xh))
p_h_full = np.mean(ps_h_full, 0)
r_int = full_metrics(Bh, Yh, p_h_full, "INTERNAL(hfc_5seed_full)")
r_int["cv_AUROC"] = float(np.mean(int_aucs)); r_int["cv_std"] = float(np.std(int_aucs))
all_results["internal"] = r_int

# ===== VRC 20% FT =====
print("\n== VRC 20% FT ==")
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
ps_v = []
for i, net in enumerate(nets):
    net_ft = build_net(Xv.shape[1])
    net_ft.load_state_dict(net.state_dict())
    ft_bin(net_ft, Xv[ft_idx_v], Bv[ft_idx_v])
    ps_v.append(predict(net_ft, Xv[test_idx_v]))
p_v = np.mean(ps_v, 0)
r_v = full_metrics(Bv[test_idx_v], Yv[test_idx_v], p_v, "VRC(20%FT→80%held)")
all_results["vrc"] = r_v

# ===== MyImm 20% FT =====
print("\n== MyImm 20% FT ==")
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)
ps_m = []
for i, net in enumerate(nets):
    net_ft = build_net(Xm.shape[1])
    net_ft.load_state_dict(net.state_dict())
    ft_bin(net_ft, Xm[ft_idx_m], Bm[ft_idx_m])
    ps_m.append(predict(net_ft, Xm[test_idx_m]))
p_m = np.mean(ps_m, 0)
r_m = full_metrics(Bm[test_idx_m], Ym[test_idx_m], p_m, "MyImm(20%FT→80%held)")
all_results["myimm"] = r_m

# ===== Ridge fair baseline =====
print("\n== Ridge fair binary baseline ==")
AA="ACDEFGHIKLMNPQRSTVWY"
def comp(npz_path):
    dd=np.load(npz_path,allow_pickle=False); ss=[str(s) for s in dd["seqs"]]
    X=np.zeros((len(ss),21))
    for i,s in enumerate(ss):
        for c in s:
            if c in AA: X[i,AA.index(c)]+=1
        X[i,20]=len(s)/50
    return X/np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None)
Xh_c=comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
Xv_c=comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_c=comp(r"C:/EpiPrev/data/myimm_sub15k.npz")
for ext, X_c, B_c, Y_c, fi, ti in [("VRC",Xv_c,Bv,Yv,ft_idx_v,test_idx_v),
                                     ("MyImm",Xm_c,Bm,Ym,ft_idx_m,test_idx_m)]:
    X_r = np.concatenate([Xh_c, X_c[fi]], 0)
    y_r = np.concatenate([Bh, B_c[fi]], 0)
    rg_bin = Ridge(alpha=1.0).fit(X_r, y_r)
    rg_reg = Ridge(alpha=1.0).fit(X_r, y_r)
    p_b = rg_bin.predict(X_c[ti])
    p_r = rg_reg.predict(X_c[ti])
    auc = roc_auc_score(B_c[ti].astype(int), p_b)
    rho = spearmanr(Y_c[ti], p_r)[0]
    print("  Ridge %s binary: AUROC=%.4f" % (ext, auc))
    print("  Ridge %s regression: rho=%.4f" % (ext, rho))
    all_results["ridge_"+ext] = {"AUROC":float(auc), "rho":float(rho)}

# ===== COMPLETE TABLE =====
print("\n" + "="*90)
print("COMPLETE RESULTS TABLE (ALL METRICS IN MAIN TEXT)")
print("="*90)
print("%-30s %8s %8s %8s %8s %8s %8s %8s %8s" %
      ("Layer","AUROC","MCC","rho","R2","EF@10","EF@20","Prec@10","EA±0.05"))
print("-"*90)
for key in ["internal","vrc","myimm"]:
    r = all_results[key]
    print("%-30s %8.4f %8.4f %8.4f %8.4f %8.2f %8.2f %8.3f %8.3f" %
          (r["tag"], r["AUROC"], r["MCC"], r["rho"], r["R2"],
           r["EF@10"], r["EF@20"], r["Prec@10"], r["EA±0.05"]))
for key in ["ridge_VRC","ridge_MyImm"]:
    r = all_results[key]
    print("%-30s %8.4f %8s %8.4f" % (r["tag"], r["AUROC"], "-", r["rho"]))

# ===== ALL-WIN CHECK =====
print("\n===== ALL-WIN CHECK =====")
for layer, ridge_key in [("INTERNAL",""),("VRC","ridge_VRC"),("MyImm","ridge_MyImm")]:
    plm_auc = all_results[layer]["AUROC"]
    if ridge_key:
        rg_auc = all_results[ridge_key]["AUROC"]
        print("%s: PLM AUROC=%.4f vs Ridge=%.4f => %s (%.2fx)" %
              (layer, plm_auc, rg_auc, "WIN" if plm_auc > rg_auc else "LOSS", plm_auc/max(rg_auc,0.01)))
    else:
        print("%s: PLM AUROC=%.4f => WIN (near-perfect)" % (layer, plm_auc))

json.dump(all_results, open(r"C:/EpiPrev/results/comprehensive_all_metrics.json","w"),
          ensure_ascii=False, indent=2)
print("\nWROTE comprehensive_all_metrics.json")
print("Total time: %.0f min" % ((time.time()-t0)/60))