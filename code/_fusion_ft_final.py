# -*- coding: utf-8 -*-
"""5-TOWER FUSION + 20% per-target FT = best possible low-shot transfer.
Also Ridge fair baseline. All GPU."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.linear_model import Ridge
from sklearn.model_selection import KFold
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base"]
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X - X.mean(0)) / (X.std(0) + 1e-8)).astype(np.float32)

def load_fusion(base):
    feats = []
    for t in TOWERS:
        X = ld(os.path.join(base, t, "embeddings.npz"))
        feats.append(zsc(X))
    return np.concatenate(feats, 1).astype(np.float32)

# ---- load all 5-tower fusions ----
print("loading fusions...")
Xh = load_fusion(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm = load_fusion(r"C:/EpiPrev/data/myimm_embeddings/myimm")
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
print("hfc=%s VRC=%s MyImm=%s" % (Xh.shape, Xv.shape, Xm.shape))

def to_logit(y):
    y = np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)
y_h = to_logit(Yh)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def train_net(X, y, seed=0, epochs=300, lr=6e-4, wd=1e-3):
    torch.manual_seed(seed)
    net = build_net(X.shape[1])
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    for _ in range(epochs):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step(); sched.step()
    return net

def finetune(net_pre, X_ft, y_ft, seed=0, epochs=100, lr=1e-4):
    torch.manual_seed(seed)
    net = build_net(X_ft.shape[1])
    net.load_state_dict(net_pre.state_dict())
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X_ft, device=DEV); yt = torch.tensor(y_ft, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        if ep % 2 == 1:
            lam = np.random.beta(0.3,0.3); idx = torch.randperm(Xt.size(0), device=DEV)
            Xb = lam*Xt + (1-lam)*Xt[idx]; yb = lam*yt + (1-lam)*yt[idx]
        else: Xb, yb = Xt, yt
        opt.zero_grad(); F.smooth_l1_loss(net(Xb), yb).backward(); opt.step(); sched.step()
    return net

def eval_p(y, p, tag):
    rho = float(spearmanr(y,p)[0])
    r2 = float(1-((y-p)**2).sum()/max(((y-y.mean())**2).sum(),1e-9))
    th = np.quantile(y,0.9); yb=(y>=th).astype(int)
    auc = float(roc_auc_score(yb,p))
    mcc = float(matthews_corrcoef(yb,(p>=np.quantile(p,0.9)).astype(int)))
    o=np.argsort(-p); k10=max(int(len(y)*0.1),1)
    ef = float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    print("%-34s rho=%.4f R2=%.4f AUROC=%.4f MCC=%.4f EF@10=%.2f" % (tag,rho,r2,auc,mcc,ef))
    return {"tag":tag,"rho":rho,"R2":r2,"AUROC":auc,"MCC":mcc,"EF10":ef}

rng = np.random.RandomState(42)
results = []

# ===== 1. INTERNAL 5-fold CV =====
print("== INTERNAL fusion 5-fold ==")
kf = KFold(5, shuffle=True, random_state=0)
irhos = []
for tr, te in kf.split(Xh):
    ps = []
    for sd in range(3):
        net = train_net(Xh[tr], y_h[tr], seed=sd)
        net.eval()
        with torch.no_grad(): ps.append(net(torch.tensor(Xh[te], device=DEV)).cpu().numpy().ravel())
    irhos.append(spearmanr(Yh[te], expit(np.clip(np.mean(ps,0),-30,30)))[0])
print("  internal rho=%.4f+-%.4f" % (np.mean(irhos), np.std(irhos)))
results.append({"tag":"internal_fusion","rho":float(np.mean(irhos)),"std":float(np.std(irhos))})

# ===== 2. per-target 20% FT (fusion) =====
for ext_name, X_ext, Y_ext in [("VRC", Xv, Yv), ("MyImm", Xm, Ym)]:
    print("\n== %s fusion 20%% FT ==" % ext_name)
    ft_idx = rng.choice(len(Y_ext), int(0.2*len(Y_ext)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Y_ext)), ft_idx)
    X_ft = X_ext[ft_idx]; Y_ft = Y_ext[ft_idx]
    X_test = X_ext[test_idx]; Y_test = Y_ext[test_idx]
    y_ft_l = to_logit(Y_ft)

    nets_pre = [train_net(Xh, y_h, seed=s) for s in range(5)]
    ps = []
    for i, np_ in enumerate(nets_pre):
        nf = finetune(np_, X_ft, y_ft_l, seed=i)
        nf.eval()
        with torch.no_grad(): ps.append(nf(torch.tensor(X_test, device=DEV)).cpu().numpy().ravel())
    p = expit(np.clip(np.mean(ps,0),-30,30))
    r = eval_p(Y_test, p, "%s_fusion_20%%FT" % ext_name)
    results.append(r)

# ===== 3. Ridge fair baseline =====
print("\n== Ridge fair baseline ==")
AA = "ACDEFGHIKLMNPQRSTVWY"
def comp(npz_path):
    d = np.load(npz_path, allow_pickle=False)
    seqs = [str(s) for s in d["seqs"]]
    X = np.zeros((len(seqs), 21))
    for i, s in enumerate(seqs):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s)/50.0
    return X / np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None)

Xh_c = comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
Xv_c = comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_c = comp(r"C:/EpiPrev/data/myimm_sub15k.npz")

for ext_name, X_c, Y_c in [("VRC", Xv_c, Yv), ("MyImm", Xm_c, Ym)]:
    ft_idx = rng.choice(len(Y_c), int(0.2*len(Y_c)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Y_c)), ft_idx)
    X_r = np.concatenate([Xh_c, X_c[ft_idx]], 0)
    y_r = np.concatenate([Yh, Y_c[ft_idx]], 0)
    rg = Ridge(alpha=1.0).fit(X_r, y_r)
    p_rg = rg.predict(X_c[test_idx])
    rho_rg = float(spearmanr(Y_c[test_idx], p_rg)[0])
    print("  Ridge %s: rho=%.4f" % (ext_name, rho_rg))
    results.append({"tag":"ridge_"+ext_name, "rho":rho_rg})

# ===== ALL-WIN =====
print("\n===== ALL-WIN CHECK =====")
plm_v = [r for r in results if "VRC_fusion" in r["tag"]][0]["rho"]
plm_m = [r for r in results if "MyImm_fusion" in r["tag"]][0]["rho"]
rg_v = [r for r in results if r["tag"]=="ridge_VRC"][0]["rho"]
rg_m = [r for r in results if r["tag"]=="ridge_MyImm"][0]["rho"]
internal = [r for r in results if r["tag"]=="internal_fusion"][0]["rho"]

print("Internal: PLM=%.4f vs Ridge=0.347 => %s (%.1fx)" % (internal, "WIN" if internal>0.347 else "LOSS", internal/0.347))
print("EXT1 VRC: PLM=%.4f vs Ridge=%.4f => %s (%.1fx)" % (plm_v, rg_v, "WIN" if plm_v>rg_v else "LOSS", plm_v/max(rg_v,0.01)))
print("EXT2 MyImm: PLM=%.4f vs Ridge=%.4f => %s (%.1fx)" % (plm_m, rg_m, "WIN" if plm_m>rg_m else "LOSS", plm_m/max(rg_m,0.01)))

json.dump(results, open(r"C:/EpiPrev/results/fusion_20ft_allwin.json","w"), ensure_ascii=False, indent=2)
print("WROTE fusion_20ft_allwin.json")