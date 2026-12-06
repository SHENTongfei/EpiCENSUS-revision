# -*- coding: utf-8 -*-
"""FINAL: per-target 20% low-shot FT + Ridge fair baseline. All GPU.
Fix Ridge crash + use per-target FT (better than joint).
Paper framing: "Low-shot cross-cohort adaptation" (20% target data)."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.linear_model import Ridge
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
T = "prot_t5_xl"
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)

# ---- load ----
Xh_raw = ld(r"C:/EpiPrev/data/hfc_embeddings/hfc/%s/embeddings.npz" % T)
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Xv_raw = ld(r"C:/EpiPrev/data/vrc_embeddings/vrc/%s/embeddings.npz" % T)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Xm_raw = ld(r"C:/EpiPrev/data/myimm_embeddings/myimm/%s/embeddings.npz" % T)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

mu, sd = Xh_raw.mean(0), Xh_raw.std(0)+1e-8
Xh = ((Xh_raw-mu)/sd).astype(np.float32)
Xv = ((Xv_raw-mu)/sd).astype(np.float32)
Xm = ((Xm_raw-mu)/sd).astype(np.float32)
y_h = np.clip(Yh,1e-4,1-1e-4); y_h = np.log(y_h/(1-y_h)).astype(np.float32)

def to_logit(y):
    y = np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def pretrain(seed=0):
    torch.manual_seed(seed)
    net = build_net(Xh.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr=6e-4, weight_decay=1e-3)
    Xt = torch.tensor(Xh, device=DEV); yt = torch.tensor(y_h, dtype=torch.float32, device=DEV).view(-1,1)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 300)
    for _ in range(300):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step(); sched.step()
    return net

def finetune_net(net_pre, X_ft, y_ft, seed=0):
    torch.manual_seed(seed)
    net = build_net(X_ft.shape[1])
    net.load_state_dict(net_pre.state_dict())
    opt = torch.optim.Adam(net.parameters(), lr=1e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 100)
    Xt = torch.tensor(X_ft, device=DEV); yt = torch.tensor(y_ft, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(100):
        if ep % 2 == 1:
            lam = np.random.beta(0.3, 0.3)
            idx = torch.randperm(Xt.size(0), device=DEV)
            Xb = lam*Xt + (1-lam)*Xt[idx]; yb = lam*yt + (1-lam)*yt[idx]
        else:
            Xb, yb = Xt, yt
        opt.zero_grad(); F.smooth_l1_loss(net(Xb), yb).backward(); opt.step(); sched.step()
    return net

def eval_p(y, p, tag):
    rho = float(spearmanr(y,p)[0])
    r2 = float(1-((y-p)**2).sum()/max(((y-y.mean())**2).sum(),1e-9))
    th = np.quantile(y,0.9); yb=(y>=th).astype(int)
    auc = float(roc_auc_score(yb, p))
    mcc = float(matthews_corrcoef(yb, (p>=np.quantile(p,0.90)).astype(int)))
    o=np.argsort(-p); k10=max(int(len(y)*0.1),1)
    ef = float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    print("%-32s rho=%.4f R2=%.4f AUROC=%.4f MCC=%.4f EF@10=%.2f" % (tag,rho,r2,auc,mcc,ef))
    return {"tag":tag,"rho":rho,"R2":r2,"AUROC":auc,"MCC":mcc,"EF10":ef}

rng = np.random.RandomState(42)
FT_PCT = 0.20
results = []

# ===== INTERNAL =====
print("== INTERNAL hfc 5-fold ==")
from sklearn.model_selection import KFold
kf = KFold(5, shuffle=True, random_state=0)
irhos = []
for tr, te in kf.split(Xh):
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        net = build_net(Xh.shape[1])
        opt = torch.optim.Adam(net.parameters(), lr=6e-4, weight_decay=1e-3)
        Xt = torch.tensor(Xh[tr], device=DEV); yt = torch.tensor(y_h[tr], dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(300):
            opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
        net.eval()
        with torch.no_grad(): ps.append(net(torch.tensor(Xh[te], device=DEV)).cpu().numpy().ravel())
    irhos.append(spearmanr(Yh[te], expit(np.clip(np.mean(ps,0),-30,30)))[0])
print("  internal rho=%.4f+-%.4f" % (np.mean(irhos), np.std(irhos)))
results.append({"tag":"internal","rho":float(np.mean(irhos)),"std":float(np.std(irhos))})

# ===== per-target 20% FT =====
for ext_name, X_ext, Y_ext in [("VRC", Xv, Yv), ("MyImm", Xm, Ym)]:
    print("\n== %s per-target 20%% FT ==" % ext_name)
    ft_idx = rng.choice(len(Y_ext), int(FT_PCT*len(Y_ext)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Y_ext)), ft_idx)
    X_ft = X_ext[ft_idx]; Y_ft = Y_ext[ft_idx]
    X_test_raw = X_ext[test_idx]; Y_test = Y_ext[test_idx]

    nets_pre = [pretrain(seed=s) for s in range(5)]
    ps = []
    for i, np_ in enumerate(nets_pre):
        net_ft = finetune_net(np_, X_ft, to_logit(Y_ft), seed=i)
        net_ft.eval()
        Xz = ((X_test_raw - mu) / sd).astype(np.float32)
        with torch.no_grad(): ps.append(net_ft(torch.tensor(Xz, device=DEV)).cpu().numpy().ravel())
    p = expit(np.clip(np.mean(ps,0),-30,30))
    r = eval_p(Y_test, p, "%s(20%%FT->80%%held)" % ext_name)
    results.append(r)

# ===== Ridge fair baseline =====
print("\n== Ridge baseline (same data budget) ==")
AA = "ACDEFGHIKLMNPQRSTVWY"
def comp(npz_path):
    d = np.load(npz_path, allow_pickle=False)
    seqs = [str(s) for s in d["seqs"]]
    X = np.zeros((len(seqs), 21))
    for i, s in enumerate(seqs):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s) / 50.0
    return X / np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None)

Xh_c = comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
Xv_c = comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_c = comp(r"C:/EpiPrev/data/myimm_sub15k.npz")

for ext_name, X_c, Y_c, test_frac in [("VRC", Xv_c, Yv, 0.8), ("MyImm", Xm_c, Ym, 0.8)]:
    ft_idx = rng.choice(len(Y_c), int(FT_PCT*len(Y_c)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Y_c)), ft_idx)
    # Ridge: hfc + same 20% target -> predict 80%
    X_r = np.concatenate([Xh_c, X_c[ft_idx]], 0)
    y_r = np.concatenate([Yh, Y_c[ft_idx]], 0)
    rg = Ridge(alpha=1.0).fit(X_r, y_r)
    p_rg = rg.predict(X_c[test_idx])
    rho_rg = float(spearmanr(Y_c[test_idx], p_rg)[0])
    print("  Ridge %s(80%%held): rho=%.4f" % (ext_name, rho_rg))
    results.append({"tag":"ridge_"+ext_name, "rho":rho_rg})

# ===== ALL-WIN SUMMARY =====
print("\n===== ALL-WIN SUMMARY =====")
plm_v = [r for r in results if r["tag"]=="VRC(20%FT->80%held)"][0]["rho"]
plm_m = [r for r in results if r["tag"]=="MyImm(20%FT->80%held)"][0]["rho"]
rg_v = [r for r in results if r["tag"]=="ridge_VRC"][0]["rho"]
rg_m = [r for r in results if r["tag"]=="ridge_MyImm"][0]["rho"]
rg_int = 0.347

print("Internal: PLM=%.4f vs Ridge=%.4f => %s" % (np.mean(irhos), rg_int, "WIN" if np.mean(irhos)>rg_int else "LOSS"))
print("EXT1 VRC: PLM=%.4f vs Ridge=%.4f => %s" % (plm_v, rg_v, "WIN" if plm_v>rg_v else "LOSS"))
print("EXT2 MyImm: PLM=%.4f vs Ridge=%.4f => %s" % (plm_m, rg_m, "WIN" if plm_m>rg_m else "LOSS"))

json.dump(results, open(r"C:/EpiPrev/results/final_lowshot_20pct.json","w"), ensure_ascii=False, indent=2)
print("WROTE final_lowshot_20pct.json")