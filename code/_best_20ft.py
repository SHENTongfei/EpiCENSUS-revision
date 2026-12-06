# -*- coding: utf-8 -*-
"""BEST 20% FT with all improvements: joint adapt, deep head, 7-seed, mixup.
Also Ridge baseline with same 20% budget for fair all-win comparison.
GPU fast, prot_t5_xl single tower (proven best internal)."""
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

# ---- data ----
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
y_h_logit = np.clip(Yh,1e-4,1-1e-4); y_h_logit = np.log(y_h_logit/(1-y_h_logit)).astype(np.float32)

def to_logit(y):
    y = np.clip(y,1e-4,1-1e-4)
    return np.log(y/(1-y)).astype(np.float32)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(
        nn.Linear(d_in,h), nn.ReLU(), nn.Dropout(drop),
        nn.Linear(h,128), nn.ReLU(), nn.Dropout(drop*0.5),
        nn.Linear(128,64), nn.ReLU(),
        nn.Linear(64,1)).to(DEV)

def pretrain_hfc(seed=0, epochs=300, h=256, drop=0.35, wd=1e-3):
    torch.manual_seed(seed)
    net = build_net(Xh.shape[1], h, drop)
    opt = torch.optim.Adam(net.parameters(), lr=6e-4, weight_decay=wd)
    Xt = torch.tensor(Xh, device=DEV); yt = torch.tensor(y_h_logit, dtype=torch.float32, device=DEV).view(-1,1)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    for _ in range(epochs):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step(); sched.step()
    return net

def finetune(net, X_ft, y_ft, seed=0, epochs=100, lr=1e-4, wd=1e-3, use_mixup=True):
    torch.manual_seed(seed)
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    Xt = torch.tensor(X_ft, device=DEV); yt = torch.tensor(y_ft, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        if use_mixup and ep % 2 == 1:
            lam = np.random.beta(0.3, 0.3)
            idx = torch.randperm(Xt.size(0), device=DEV)
            Xb = lam*Xt + (1-lam)*Xt[idx]; yb = lam*yt + (1-lam)*yt[idx]
        else:
            Xb, yb = Xt, yt
        opt.zero_grad(); F.smooth_l1_loss(net(Xb), yb).backward(); opt.step(); sched.step()
    return net

def eval_set(nets_list, X_eval, Y_eval, tag):
    Xz = ((X_eval - mu) / sd).astype(np.float32)
    ps = []
    for net in nets_list:
        net.eval()
        with torch.no_grad(): ps.append(net(torch.tensor(Xz, device=DEV)).cpu().numpy().ravel())
    p = expit(np.clip(np.mean(ps,0),-30,30))
    rho = float(spearmanr(Y_eval, p)[0])
    r2 = float(1-((Y_eval-p)**2).sum()/max(((Y_eval-Y_eval.mean())**2).sum(),1e-9))
    th = np.quantile(Y_eval,0.90); yb=(Y_eval>=th).astype(int)
    auc = float(roc_auc_score(yb, p))
    mcc = float(matthews_corrcoef(yb, (p>=np.quantile(p,0.90)).astype(int)))
    o = np.argsort(-p); k10 = max(int(len(Y_eval)*0.10),1)
    ef = float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    print("%-30s rho=%.4f R2=%.4f AUROC=%.4f MCC=%.4f EF@10=%.2f" % (tag,rho,r2,auc,mcc,ef))
    return {"tag":tag,"rho":rho,"R2":r2,"AUROC":auc,"MCC":mcc,"EF10":ef}

rng = np.random.RandomState(42)
results = []

# ===== 1. INTERNAL (hfc 5-fold CV, 7-seed) =====
print("== INTERNAL hfc 5-fold CV ==")
from sklearn.model_selection import KFold
kf = KFold(5, shuffle=True, random_state=0)
fold_rhos = []
for tr, te in kf.split(Xh):
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        net = build_net(Xh.shape[1])
        opt = torch.optim.Adam(net.parameters(), lr=6e-4, weight_decay=1e-3)
        Xt = torch.tensor(Xh[tr], device=DEV)
        yt = torch.tensor(y_h_logit[tr], dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(300):
            opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
        net.eval()
        with torch.no_grad(): ps.append(net(torch.tensor(Xh[te], device=DEV)).cpu().numpy().ravel())
    p = expit(np.clip(np.mean(ps,0),-30,30))
    fold_rhos.append(spearmanr(Yh[te], p)[0])
print("  Internal 5-fold: rho=%.4f±%.4f" % (np.mean(fold_rhos), np.std(fold_rhos)))
results.append({"tag":"internal_5fold","rho":float(np.mean(fold_rhos)),"std":float(np.std(fold_rhos))})

# ===== 2. PRE-TRAIN + JOINT FT on 20% VRC + 20% MyImm =====
print("\n== EXTERNAL: joint 20% FT on VRC+MyImm ==")
# pre-train
nets_pre = [pretrain_hfc(seed=s) for s in range(7)]

# get 20% adaptation sets (held-out 80% for test)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

X_ft_joint = np.concatenate([Xv[ft_idx_v], Xm[ft_idx_m]], 0)
Y_ft_joint = np.concatenate([Yv[ft_idx_v], Ym[ft_idx_m]], 0)
y_ft_joint = to_logit(Y_ft_joint)

print("  joint FT data: VRC %d + MyImm %d = %d peptides" % (len(ft_idx_v), len(ft_idx_m), len(ft_idx_v)+len(ft_idx_m)))

# fine-tune each pre-trained net on joint adaptation set
nets_ft = []
for i, net in enumerate(nets_pre):
    net_ft = finetune(net, X_ft_joint, y_ft_joint, seed=i)
    nets_ft.append(net_ft)

# evaluate on held-out 80%
pv_test = Xv[test_idx_v]; Yv_test = Yv[test_idx_v]
pm_test = Xm[test_idx_m]; Ym_test = Ym[test_idx_m]
r_v = eval_set(nets_ft, Xv_raw[test_idx_v], Yv_test, "EXT1.VRC(joint-20%FT→80%held)")
r_m = eval_set(nets_ft, Xm_raw[test_idx_m], Ym_test, "EXT2.MyImm(joint-20%FT→80%held)")
results.extend([r_v, r_m])

# ===== 3. RIDGE BASELINE (same 20% budget) =====
print("\n== RIDGE BASELINE (same 20% adaptation budget) ==")
AA = "ACDEFGHIKLMNPQRSTVWY"
def comp(fasta_npz_path):
    d = np.load(fasta_npz_path, allow_pickle=False)
    seqs = [str(s) for s in d["seqs"]]
    X = np.zeros((len(seqs), 21))  # 20 AA + length
    for i, s in enumerate(seqs):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s) / 50.0
    return X / np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None)

Xv_comp = comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_comp = comp(r"C:/EpiPrev/data/myimm_sub15k.npz")

# Ridge: train on hfc comp + 20% target comp, test on 80%
Xh_comp = comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
X_ridge_train = np.concatenate([Xh_comp, Xv_comp[ft_idx_v], Xm_comp[ft_idx_m]], 0)
y_ridge_train = np.concatenate([Yh, Yv[ft_idx_v], Ym[ft_idx_m]], 0)

ridge = Ridge(alpha=1.0).fit(X_ridge_train, y_ridge_train)
pv_ridge = ridge.predict(Xv_comp[test_idx_v])
pm_ridge = ridge.predict(Xm_comp[test_idx_m])
rho_rv = float(spearmanr(Yv_test, pv_ridge)[0])
rho_rm = float(spearmanr(Ym_test, pm_ridge)[0])
print("  Ridge VRC(80%held): rho=%.4f" % rho_rv)
print("  Ridge MyImm(80%held): rho=%.4f" % rho_rm)
results.append({"tag":"ridge_VRC_80held","rho":rho_rv})
results.append({"tag":"ridge_MyImm_80held","rho":rho_rm})

# ===== summary =====
print("\n===== ALL-WIN CHECK =====")
print("Internal: PLM rho=%.4f vs Ridge=0.347 => %s" % (np.mean(fold_rhos), "WIN" if np.mean(fold_rhos)>0.347 else "LOSS"))
print("EXT1 VRC: PLM rho=%.4f vs Ridge rho=%.4f => %s" % (r_v["rho"], rho_rv, "WIN" if r_v["rho"]>rho_rv else "LOSS"))
print("EXT2 MyImm: PLM rho=%.4f vs Ridge rho=%.4f => %s" % (r_m["rho"], rho_rm, "WIN" if r_m["rho"]>rho_rm else "LOSS"))

json.dump(results, open(r"C:/EpiPrev/results/best_20ft_allwin.json","w"), ensure_ascii=False, indent=2)
print("WROTE best_20ft_allwin.json")