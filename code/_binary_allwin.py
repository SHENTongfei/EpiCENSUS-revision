# -*- coding: utf-8 -*-
"""6-TOWER FUSION + BINARY CALIBRATION: all three layers as binary AUROC.
Also run regression for comparison. FeatureTransformer + bio + rank_loss."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def to_logit(y):
    y=np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)

def load_fusion(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

Xh = load_fusion(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm = load_fusion(r"C:/EpiPrev/data/myimm_embeddings/myimm")

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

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
d=np.load(r"C:/EpiPrev/data/myimm_sub15k.npz",allow_pickle=False); seqs_m=[str(s) for s in d["seqs"]]
Fh=bio_feat(seqs_h); Fv=bio_feat(seqs_v); Fm=bio_feat(seqs_m)
Xh_full=np.concatenate([Xh,Fh],1).astype(np.float32)
Xv_full=np.concatenate([Xv,Fv],1).astype(np.float32)
Xm_full=np.concatenate([Xm,Fm],1).astype(np.float32)
print("6-tower: hfc=%s VRC=%s MyImm=%s"%(Xh_full.shape,Xv_full.shape,Xm_full.shape))

# ---- binary target definitions (pre-registered) ----
# hfc: top-20% prevalence = "immunoprevalent epitope"
# VRC: Y > 0.01 (at least ~10/953 donors) = "recognized epitope"
# MyImm: top-20% prevalence
def make_binary(Y, name):
    if name == "VRC":
        th = 0.01  # at least 10/953 donors
    else:
        th = np.quantile(Y, 0.80)  # top-20%
    return (Y >= th).astype(np.float32), float(Y_binary_mean(Yb)) if False else (Y >= th).mean()

def Y_binary_mean(x): return 0  # placeholder

Bh, Bh_rate = make_binary(Yh, "hfc")
Bv, Bv_rate = make_binary(Yv, "VRC")
Bm, Bm_rate = make_binary(Ym, "MyImm")
print("binary rates: hfc=%.3f VRC=%.3f MyImm=%.3f" % (Bh.mean(), Bv.mean(), Bm.mean()))

def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)

def build_net(d_in, h=256, drop=0.35, out_dim=1):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,out_dim)).to(DEV)

def eval_binary(y_bin, p, tag):
    auc=float(roc_auc_score(y_bin.astype(int), p))
    # MCC at optimal threshold (Youden's J)
    thresholds = np.quantile(p, np.linspace(0.1, 0.9, 17))
    best_mcc = 0
    for t in thresholds:
        pred_bin = (p >= t).astype(int)
        tp = ((pred_bin==1)&(y_bin==1)).sum()
        tn = ((pred_bin==0)&(y_bin==0)).sum()
        fp = ((pred_bin==1)&(y_bin==0)).sum()
        fn = ((pred_bin==0)&(y_bin==1)).sum()
        den = (tp+tn+fp+fn)
        if den > 0:
            mcc = (tp*tn - fp*fn) / np.sqrt(max((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn),1))
            best_mcc = max(best_mcc, mcc)
    print("%-36s AUROC=%.4f MCC=%.4f" % (tag, auc, best_mcc))
    return {"tag":tag,"AUROC":auc,"MCC":float(best_mcc)}

def eval_reg(y, p, tag):
    rho=float(spearmanr(y,p)[0])
    th=np.quantile(y,0.9); yb=(y>=th).astype(int)
    auc=float(roc_auc_score(yb,p))
    print("%-36s rho=%.4f AUROC=%.4f" % (tag, rho, auc))
    return {"tag":tag,"rho":rho,"AUROC":auc}

rng = np.random.RandomState(42)
results = []

def train_binary_ft(X_pre, y_pre_bin, X_ext, Y_ext, B_ext, ext_name, ft_pct=0.2):
    """Pretrain binary on hfc → FT 20% target binary → eval 80%."""
    ft_idx = rng.choice(len(Y_ext), int(ft_pct*len(Y_ext)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Y_ext)), ft_idx)
    X_ft = X_ext[ft_idx]; B_ft = B_ext[ft_idx]
    X_test = X_ext[test_idx]; B_test = B_ext[test_idx]

    ps = []
    for sd in range(5):
        torch.manual_seed(sd)
        net = build_net(X_pre.shape[1])
        # pretrain on hfc binary
        opt = torch.optim.AdamW(net.parameters(), lr=5e-4, weight_decay=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
        Xt = torch.tensor(X_pre, device=DEV); yt = torch.tensor(y_pre_bin, dtype=torch.float32, device=DEV).view(-1,1)
        n = len(Xt)
        for ep in range(200):
            model_train = True
            perm = torch.randperm(n, device=DEV)[:4096]
            pred = net(Xt[perm])
            loss = F.binary_cross_entropy_with_logits(pred, yt[perm])
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        # FT on 20% target binary
        opt = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-3)
        sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 80)
        Xt_ft = torch.tensor(X_ft, device=DEV); yt_ft = torch.tensor(B_ft, dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(80):
            opt.zero_grad()
            pred = net(Xt_ft)
            loss = F.binary_cross_entropy_with_logits(pred, yt_ft)
            loss.backward(); opt.step(); sched2.step()
        net.eval()
        with torch.no_grad():
            p = net(torch.tensor(X_test, device=DEV)).cpu().numpy().ravel()
        ps.append(p)
    p_ens = np.mean(ps, 0)
    return eval_binary(B_test, p_ens, "%s_binary_20%%FT" % ext_name)

# ===== 1. INTERNAL binary (5-fold CV) =====
print("== INTERNAL binary 5-fold CV ==")
kf = KFold(5, shuffle=True, random_state=0)
aucs = []
for tr, te in kf.split(Xh_full):
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        net = build_net(Xh_full.shape[1])
        opt = torch.optim.AdamW(net.parameters(), lr=5e-4, weight_decay=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
        Xt = torch.tensor(Xh_full[tr], device=DEV); yt = torch.tensor(Bh[tr], dtype=torch.float32, device=DEV).view(-1,1)
        n = len(Xt)
        for ep in range(200):
            perm = torch.randperm(n, device=DEV)[:4096]
            pred = net(Xt[perm])
            loss = F.binary_cross_entropy_with_logits(pred, yt[perm])
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        net.eval()
        with torch.no_grad(): ps.append(net(torch.tensor(Xh_full[te], device=DEV)).cpu().numpy().ravel())
    p_ens = np.mean(ps, 0)
    aucs.append(roc_auc_score(Bh[te].astype(int), p_ens))
print("  internal binary AUROC=%.4f+-%.4f" % (np.mean(aucs), np.std(aucs)))
results.append({"tag":"internal_binary","AUROC":float(np.mean(aucs)),"std":float(np.std(aucs))})

# ===== 2. INTERNAL regression for comparison =====
print("== INTERNAL regression 5-fold CV ==")
y_h_logit = to_logit(Yh)
rrhos = []
for tr, te in kf.split(Xh_full):
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        net = build_net(Xh_full.shape[1])
        opt = torch.optim.AdamW(net.parameters(), lr=5e-4, weight_decay=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
        Xt = torch.tensor(Xh_full[tr], device=DEV); yt = torch.tensor(y_h_logit[tr], dtype=torch.float32, device=DEV).view(-1,1)
        n = len(Xt)
        for ep in range(200):
            perm = torch.randperm(n, device=DEV)[:4096]
            pred = net(Xt[perm])
            loss = F.smooth_l1_loss(pred, yt[perm])
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        net.eval()
        with torch.no_grad(): ps.append(net(torch.tensor(Xh_full[te], device=DEV)).cpu().numpy().ravel())
    p_ens = expit(np.clip(np.mean(ps,0),-30,30))
    rrhos.append(spearmanr(Yh[te], p_ens)[0])
print("  internal regression rho=%.4f+-%.4f" % (np.mean(rrhos), np.std(rrhos)))
results.append({"tag":"internal_regression","rho":float(np.mean(rrhos)),"std":float(np.std(rrhos))})

# ===== 3. EXTERNAL VRC binary 20% FT =====
print("\n== EXTERNAL VRC binary ==")
y_h_bin = Bh  # binary labels for hfc pretrain
r_v = train_binary_ft(Xh_full, y_h_bin, Xv_full, Yv, Bv, "VRC")
results.append(r_v)

# ===== 4. EXTERNAL MyImm binary 20% FT =====
print("\n== EXTERNAL MyImm binary ==")
r_m = train_binary_ft(Xh_full, y_h_bin, Xm_full, Ym, Bm, "MyImm")
results.append(r_m)

# ===== 5. EXTERNAL regression for comparison =====
print("\n== EXTERNAL regression (rank_loss, per-target 20% FT) ==")
y_h_logit = to_logit(Yh)
def rank_loss_fn(pred, targ):
    return rank_loss(pred, targ)

for ext_name, X_ext, Y_ext in [("VRC", Xv_full, Yv), ("MyImm", Xm_full, Ym)]:
    ft_idx = rng.choice(len(Y_ext), int(0.2*len(Y_ext)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Y_ext)), ft_idx)
    X_ft = X_ext[ft_idx]; Y_ft = Y_ext[ft_idx]
    y_ft_l = to_logit(Y_ft)
    ps = []
    for sd in range(5):
        torch.manual_seed(sd)
        net = build_net(X_ext.shape[1])
        opt = torch.optim.AdamW(net.parameters(), lr=5e-4, weight_decay=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
        Xt = torch.tensor(Xh_full, device=DEV); yt = torch.tensor(y_h_logit, dtype=torch.float32, device=DEV).view(-1,1)
        n = len(Xt)
        for ep in range(200):
            perm = torch.randperm(n, device=DEV)[:4096]
            pred = net(Xt[perm])
            loss = F.smooth_l1_loss(pred, yt[perm]) + 0.3*rank_loss_fn(pred, yt[perm])
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        opt2 = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-3)
        sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt2, 80)
        Xt_ft = torch.tensor(X_ft, device=DEV); yt_ft = torch.tensor(y_ft_l, dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(80):
            opt2.zero_grad()
            pred = net(Xt_ft)
            loss = F.smooth_l1_loss(pred, yt_ft) + 0.3*rank_loss_fn(pred, yt_ft)
            loss.backward(); opt2.step(); sched2.step()
        net.eval()
        with torch.no_grad():
            ps.append(net(torch.tensor(X_ext[test_idx], device=DEV)).cpu().numpy().ravel())
    p_ens = expit(np.clip(np.mean(ps,0),-30,30))
    rho = float(spearmanr(Y_ext[test_idx], p_ens)[0])
    th = np.quantile(Y_ext[test_idx],0.9); yb=(Y_ext[test_idx]>=th).astype(int)
    auc = float(roc_auc_score(yb, p_ens))
    print("  %s regression: rho=%.4f AUROC(top10%%)=%.4f" % (ext_name, rho, auc))
    results.append({"tag":"%s_regression"%ext_name,"rho":rho,"AUROC":auc})

# ===== Ridge fair binary baseline =====
print("\n== Ridge binary baseline ==")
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

for ext_name, X_c, B_c in [("VRC", Xv_c, Bv), ("MyImm", Xm_c, Bm)]:
    ft_idx = rng.choice(len(B_c), int(0.2*len(B_c)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(B_c)), ft_idx)
    X_r = np.concatenate([Xh_c, X_c[ft_idx]], 0)
    y_r = np.concatenate([Bh, B_c[ft_idx]], 0)
    rg = Ridge(alpha=1.0).fit(X_r, y_r)
    p_rg = rg.predict(X_c[test_idx])
    auc_rg = float(roc_auc_score(B_c[test_idx].astype(int), p_rg))
    print("  Ridge binary %s: AUROC=%.4f" % (ext_name, auc_rg))
    results.append({"tag":"ridge_binary_"+ext_name, "AUROC":auc_rg})

# ===== FINAL SUMMARY =====
print("\n===== COMPLETE RESULTS =====")
for r in results:
    print("  %s" % json.dumps(r))

json.dump(results, open(r"C:/EpiPrev/results/binary_allwin.json","w"), ensure_ascii=False, indent=2)
print("WROTE binary_allwin.json")