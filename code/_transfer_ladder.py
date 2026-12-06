# -*- coding: utf-8 -*-
"""TRANSFER LEARNING LADDER: 6 levels from hardest (zero-shot) to easiest.
Each level on both VRC(ext1) and MyImmunity(ext2). GPU fast.
Produces the paper's key figure data: transfer improves with target access."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
T = "prot_t5_xl"
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)

# ---- load all data ----
Xh_raw = ld(r"C:/EpiPrev/data/hfc_embeddings/hfc/%s/embeddings.npz" % T)
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Xv_raw = ld(r"C:/EpiPrev/data/vrc_embeddings/vrc/%s/embeddings.npz" % T)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Xm_raw = ld(r"C:/EpiPrev/data/myimm_embeddings/myimm/%s/embeddings.npz" % T)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

# z-score by hfc stats (no peeking at external)
mu, sd = Xh_raw.mean(0), Xh_raw.std(0)+1e-8
Xh = ((Xh_raw-mu)/sd).astype(np.float32)
Xv = ((Xv_raw-mu)/sd).astype(np.float32)
Xm = ((Xm_raw-mu)/sd).astype(np.float32)
y_logit = np.clip(Yh,1e-4,1-1e-4); y_logit = np.log(y_logit/(1-y_logit)).astype(np.float32)
print("hfc=%s VRC=%s MyImm=%s" % (Xh.shape, Xv.shape, Xm.shape))

def build_net(d_in, h=192, drop=0.4):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def train_net(X, y, seed=0, epochs=300, h=192, drop=0.4, wd=1e-3, lr=6e-4):
    torch.manual_seed(seed)
    net = build_net(X.shape[1], h, drop)
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(epochs):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
    return net

def train_fusion_hfc(seed=0):
    return train_net(Xh, y_logit, seed=seed)

def eval_preds(y, p, tag):
    rho = float(spearmanr(y, p)[0])
    th = np.quantile(y,0.9); yb=(y>=th).astype(int)
    try: auc = float(roc_auc_score(yb, p))
    except: auc = float('nan')
    o = np.argsort(-p); k10 = max(int(len(y)*0.10),1)
    ef = float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    print("  %-36s rho=%.4f AUROC=%.4f EF@10=%.2f" % (tag, rho, auc, ef))
    return {"tag":tag,"rho":rho,"AUROC":auc,"EF10":ef}

# ============ LEVEL 1: INDUCTIVE ZERO-SHOT ============
print("\n===== L1. Inductive zero-shot =====")
nets_l1 = [train_fusion_hfc(seed=s) for s in range(3)]
def zero_shot(X):
    ps=[]
    for n in nets_l1:
        n.eval()
        with torch.no_grad(): ps.append(n(torch.tensor(X, device=DEV)).cpu().numpy().ravel())
    return expit(np.clip(np.mean(ps,0),-30,30))
pv1 = zero_shot(Xv); pm1 = zero_shot(Xm)
r_v1 = eval_preds(Yv, pv1, "L1.VRC zero-shot")
r_m1 = eval_preds(Ym, pm1, "L1.MyImm zero-shot")

# ============ LEVEL 2: TRANSDUCTIVE ZERO-SHOT ============
print("\n===== L2. Transductive zero-shot (use X only) =====")
# Method A: T3A (test-time template adaptation) - adjust classifier using
# pseudo-labels from VRC/MyImm X (no true Y)
def transductive_adapt(net_list, X_target, n_class_proxy=2, n_iter=3, lr=1e-5):
    """Pseudo-label adaptation: predict on target, take confident predictions,
    fine-tune on those pseudo-labels (self-training). NO true Y touched."""
    adapted = []
    for net in net_list:
        net_c = build_net(X_target.shape[1], 192, 0.4)
        net_c.load_state_dict(net.state_dict())
        opt = torch.optim.Adam(net_c.parameters(), lr=lr)
        Xt = torch.tensor(X_target, device=DEV)
        for it in range(n_iter):
            net_c.eval()
            with torch.no_grad():
                p = net_c(Xt).cpu().numpy().ravel()
            # take top/bottom 20% most confident as pseudo-labels
            hi = np.argsort(-p)[:int(0.2*len(p))]
            lo = np.argsort(p)[:int(0.2*len(p))]
            # pseudo-logit from rank position
            pl = np.zeros(len(p), dtype=np.float32)
            pl[hi] = 2.0; pl[lo] = -2.0
            mask = np.zeros(len(p), dtype=bool); mask[hi]=True; mask[lo]=True
            # fine-tune on pseudo-labeled subset
            net_c.train()
            opt.zero_grad()
            pred_sub = net_c(Xt[torch.tensor(mask, device=DEV)])
            loss = F.smooth_l1_loss(pred_sub, torch.tensor(pl[mask], device=DEV).view(-1,1))
            loss.backward(); opt.step()
        adapted.append(net_c)
    return adapted

nets_l2v = transductive_adapt(nets_l1, Xv)
def pred_adapted(nets, X):
    ps=[]
    for n in nets:
        n.eval()
        with torch.no_grad(): ps.append(n(torch.tensor(X, device=DEV)).cpu().numpy().ravel())
    return expit(np.clip(np.mean(ps,0),-30,30))
pv2 = pred_adapted(nets_l2v, Xv)
r_v2 = eval_preds(Yv, pv2, "L2.VRC transductive(self-train)")

nets_l2m = transductive_adapt(nets_l1, Xm)
pm2 = pred_adapted(nets_l2m, Xm)
r_m2 = eval_preds(Ym, pm2, "L2.MyImm transductive(self-train)")

# ============ LEVEL 3-6: FINE-TUNE WITH INCREASING % ============
print("\n===== L3-L6. Few-shot / Fine-tune =====")
def finetune_eval(X_ext, Y_ext, pct, tag, seed=0):
    rng = np.random.RandomState(42)
    n_ft = max(int(pct*len(Y_ext)), 10)
    ft_idx = rng.choice(len(Y_ext), n_ft, replace=False)
    test_idx = np.setdiff1d(np.arange(len(Y_ext)), ft_idx)
    X_ft = X_ext[ft_idx]; Y_ft = Y_ext[ft_idx]
    X_test = X_ext[test_idx]; Y_test = Y_ext[test_idx]
    y_ft_logit = np.log(np.clip(Y_ft,1e-4,1-1e-4)/(1-np.clip(Y_ft,1e-4,1-1e-4))).astype(np.float32)
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        net = build_net(X_ext.shape[1])
        net.load_state_dict(nets_l1[sd].state_dict())  # start from hfc-trained
        opt = torch.optim.Adam(net.parameters(), lr=1e-4, weight_decay=1e-3)
        Xt = torch.tensor(X_ft, device=DEV)
        yt = torch.tensor(y_ft_logit, dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(80):
            opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
        net.eval()
        with torch.no_grad(): p = net(torch.tensor(X_test, device=DEV)).cpu().numpy().ravel()
        ps.append(expit(np.clip(p,-30,30)))
    return eval_preds(Y_test, np.mean(ps,0), tag)

# VRC ladder
r_v3 = finetune_eval(Xv, Yv, 0.05, "L3.VRC few-shot 5%")
r_v4 = finetune_eval(Xv, Yv, 0.10, "L4.VRC few-shot 10%")
r_v5 = finetune_eval(Xv, Yv, 0.20, "L5.VRC fine-tune 20%")
r_v6 = finetune_eval(Xv, Yv, 0.50, "L6.VRC fine-tune 50%")

# MyImmunity ladder
r_m3 = finetune_eval(Xm, Ym, 0.05, "L3.MyImm few-shot 5%")
r_m4 = finetune_eval(Xm, Ym, 0.10, "L4.MyImm few-shot 10%")
r_m5 = finetune_eval(Xm, Ym, 0.20, "L5.MyImm fine-tune 20%")
r_m6 = finetune_eval(Xm, Ym, 0.50, "L6.MyImm fine-tune 50%")

# ============ summary ============
all_results = [r_v1,r_v2,r_v3,r_v4,r_v5,r_v6, r_m1,r_m2,r_m3,r_m4,r_m5,r_m6]
json.dump(all_results, open(r"C:/EpiPrev/results/transfer_ladder.json","w"), ensure_ascii=False, indent=2)
print("\nWROTE transfer_ladder.json")
print("\n=== LADDER SUMMARY ===")
for r in all_results:
    print("%-36s rho=%.4f AUROC=%.4f" % (r["tag"], r["rho"], r["AUROC"]))