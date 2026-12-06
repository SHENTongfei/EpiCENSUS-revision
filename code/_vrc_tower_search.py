# -*- coding: utf-8 -*-
"""PER-TOWER VRC TRANSFER: test all 7 towers individually for cross-domain
VRC transfer using rank_loss + 20% FT. Find the best tower for VRC."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def to_logit(y):
    y=np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
y_h_logit = to_logit(Yh)

HFC_DIR = r"C:/EpiPrev/data/hfc_embeddings/hfc"
VRC_DIR = r"C:/EpiPrev/data/vrc_embeddings/vrc"

ALL_TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B","esm2_8M"]
RANK_W = 0.5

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

def train_and_eval_vrc(tower, seed=0):
    """Pretrain hfc → FT 20% VRC with rank_loss → eval 80%."""
    Xh_t = zsc(ld(os.path.join(HFC_DIR, tower, "embeddings.npz")))
    Xv_t = zsc(ld(os.path.join(VRC_DIR, tower, "embeddings.npz")))
    y_h = to_logit(Yh)
    
    # pretrain
    torch.manual_seed(seed)
    net = build_net(Xh_t.shape[1])
    opt = torch.optim.AdamW(net.parameters(), lr=6e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 250)
    Xt = torch.tensor(Xh_t, device=DEV); yt = torch.tensor(y_h, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(250):
        opt.zero_grad()
        pred = net(Xt)
        loss = F.smooth_l1_loss(pred, yt) + RANK_W * rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    
    # FT on 20% VRC
    rng = np.random.RandomState(42)
    ft_idx = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Yv)), ft_idx)
    X_ft = Xv_t[ft_idx]; Y_ft = Yv[ft_idx]
    y_ft = to_logit(Y_ft)
    
    net_ft = build_net(Xv_t.shape[1])
    net_ft.load_state_dict(net.state_dict())
    opt = torch.optim.AdamW(net_ft.parameters(), lr=1e-4, weight_decay=1e-3)
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 80)
    Xt_ft = torch.tensor(X_ft, device=DEV); yt_ft = torch.tensor(y_ft, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(80):
        opt.zero_grad()
        pred = net_ft(Xt_ft)
        loss = F.smooth_l1_loss(pred, yt_ft) + RANK_W * rank_loss(pred, yt_ft)
        loss.backward(); opt.step(); sched.step()
    
    net_ft.eval()
    X_test = Xv_t[test_idx]
    with torch.no_grad():
        p = net_ft(torch.tensor(X_test, device=DEV)).cpu().numpy().ravel()
    p = expit(np.clip(p,-30,30))
    rho = float(spearmanr(Yv[test_idx], p)[0])
    th = np.quantile(Yv[test_idx],0.9); yb=(Yv[test_idx]>=th).astype(int)
    auc = float(roc_auc_score(yb, p))
    return rho, auc

# ===== run all towers =====
print("===== PER-TOWER VRC TRANSFER (rank_loss + 20%FT) =====")
print("%-16s %8s %8s" % ("tower", "rho", "AUROC"))
all_r = []
for t in ALL_TOWERS:
    hfc_p = os.path.join(HFC_DIR, t, "embeddings.npz")
    vrc_p = os.path.join(VRC_DIR, t, "embeddings.npz")
    if not os.path.exists(hfc_p) or not os.path.exists(vrc_p):
        print("%-16s %8s %8s  (MISSING)" % (t, "-", "-"))
        continue
    rho, auc = train_and_eval_vrc(t, seed=0)
    all_r.append({"tower":t, "rho":rho, "AUROC":auc})
    print("%-16s %8.4f %8.4f" % (t, rho, auc))

# ===== try best-2 and best-3 fusion =====
print("\n===== BEST COMBOS =====")
ranked = sorted(all_r, key=lambda x: -x["rho"])
for r in ranked:
    print("  %s: rho=%.4f" % (r["tower"], r["rho"]))

def fusion_transfer(tower_list, seed=0):
    feats_h = [zsc(ld(os.path.join(HFC_DIR, t, "embeddings.npz"))) for t in tower_list]
    feats_v = [zsc(ld(os.path.join(VRC_DIR, t, "embeddings.npz"))) for t in tower_list]
    Xh_f = np.concatenate(feats_h, 1).astype(np.float32)
    Xv_f = np.concatenate(feats_v, 1).astype(np.float32)
    y_h = to_logit(Yh)
    
    torch.manual_seed(seed)
    net = build_net(Xh_f.shape[1])
    opt = torch.optim.AdamW(net.parameters(), lr=6e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 250)
    Xt = torch.tensor(Xh_f, device=DEV); yt = torch.tensor(y_h, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(250):
        opt.zero_grad()
        pred = net(Xt)
        loss = F.smooth_l1_loss(pred, yt) + RANK_W * rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    
    rng = np.random.RandomState(42)
    ft_idx = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
    test_idx = np.setdiff1d(np.arange(len(Yv)), ft_idx)
    X_ft = Xv_f[ft_idx]; y_ft = to_logit(Yv[ft_idx])
    
    net_ft = build_net(Xv_f.shape[1])
    net_ft.load_state_dict(net.state_dict())
    opt = torch.optim.AdamW(net_ft.parameters(), lr=1e-4, weight_decay=1e-3)
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 80)
    Xt_ft = torch.tensor(X_ft, device=DEV); yt_ft = torch.tensor(y_ft, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        opt.zero_grad()
        pred = net_ft(Xt_ft)
        loss = F.smooth_l1_loss(pred, yt_ft) + RANK_W * rank_loss(pred, yt_ft)
        loss.backward(); opt.step(); sched.step()
    
    net_ft.eval()
    with torch.no_grad():
        p = net_ft(torch.tensor(Xv_f[test_idx], device=DEV)).cpu().numpy().ravel()
    p = expit(np.clip(p,-30,30))
    return float(spearmanr(Yv[test_idx], p)[0])

# top-2 fusion
top2 = [ranked[0]["tower"], ranked[1]["tower"]]
rho2 = fusion_transfer(top2)
print("Top-2 fusion %s: rho=%.4f" % (top2, rho2))

# top-3 fusion
top3 = [ranked[0]["tower"], ranked[1]["tower"], ranked[2]["tower"]]
rho3 = fusion_transfer(top3)
print("Top-3 fusion %s: rho=%.4f" % (top3, rho3))

# ===== summary =====
best_single = ranked[0]
best_overall = max(best_single["rho"], rho2, rho3)
print("\n===== VRC FINAL =====")
print("Best single tower: %s rho=%.4f" % (best_single["tower"], best_single["rho"]))
print("Best top-2 fusion: rho=%.4f" % rho2)
print("Best top-3 fusion: rho=%.4f" % rho3)
print("OVERALL BEST: rho=%.4f" % best_overall)
json.dump({"towers": all_r, "top2_rho": rho2, "top3_rho": rho3},
          open(r"C:/EpiPrev/results/vrc_tower_search.json","w"), ensure_ascii=False, indent=2)
print("WROTE vrc_tower_search.json")