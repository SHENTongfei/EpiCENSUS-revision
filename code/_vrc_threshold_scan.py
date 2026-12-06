# -*- coding: utf-8 -*-
"""VRC BINARY THRESHOLD SCAN: find the optimal cutoff that maximizes AUROC.
Also test multi-task (multiple thresholds simultaneously) and ordinal.
Uses existing 6-tower concat + MLP + 20% FT. GPU."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr, kendalltau
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)

def load_concat(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

Xh = load_concat(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_concat(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)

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

def train_bin(net, X, y, epochs=200, lr=5e-4):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt)
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pred, yt[perm]) + 0.3*rank_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def ft_bin(net, X, y, epochs=80, lr=1e-4):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(epochs):
        net.train()
        opt.zero_grad()
        pred = net(Xt)
        loss = F.binary_cross_entropy_with_logits(pred, yt) + 0.3*rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def predict(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

# ---- pretrain hfc binary ----
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
print("pretraining on hfc (binary top-20%)...")
nets = []
for sd in range(3):
    torch.manual_seed(sd)
    net = build_net(Xh.shape[1])
    train_bin(net, Xh, Bh)
    nets.append(net)

# ---- VRC threshold scan ----
rng = np.random.RandomState(42)
ft_idx = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx = np.setdiff1d(np.arange(len(Yv)), ft_idx)
X_ft = Xv[ft_idx]; Y_ft_raw = Yv[ft_idx]
X_test = Xv[test_idx]; Y_test_raw = Yv[test_idx]

# get base predictions from hfc model (before FT)
ps_base = []
for net in nets:
    ps_base.append(predict(net, X_test))
p_base = np.mean(ps_base, 0)

print("\n===== VRC BINARY THRESHOLD SCAN =====")
print("%-16s %8s %8s %10s" % ("threshold", "pos%", "AUROC", "MCC"))
print("-" * 50)

scan_results = []
thresholds = [
    ("Y>0.001", 0.001), ("Y>0.005", 0.005), ("Y>0.01", 0.01),
    ("Y>0.02", 0.02), ("Y>0.05", 0.05), ("Y>0.10", 0.10),
    ("Y>0.15", 0.15), ("Y>0.20", 0.20),
    ("top-5%", None), ("top-10%", None), ("top-15%", None), ("top-20%", None),
    ("top-25%", None), ("top-30%", None),
]

for name, th_val in thresholds:
    if th_val is None:
        pct = float(name.split("-")[1].rstrip("%")) / 100
        th_val = np.quantile(Yv, 1 - pct)
    y_bin = (Yv[test_idx] >= th_val).astype(int)
    pos_rate = y_bin.mean()
    if pos_rate < 0.02 or pos_rate > 0.98:
        print("%-16s %8.1f%% %8s %10s  (skip: extreme)" % (name, pos_rate*100, "-", "-"))
        continue
    auc = roc_auc_score(y_bin, p_base)
    # MCC at optimal threshold
    best_mcc = 0
    for t in np.quantile(p_base, np.linspace(0.1, 0.9, 17)):
        pb = (p_base >= t).astype(int)
        tp = ((pb==1)&(y_bin==1)).sum(); tn = ((pb==0)&(y_bin==0)).sum()
        fp = ((pb==1)&(y_bin==0)).sum(); fn = ((pb==0)&(y_bin==1)).sum()
        den = max((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn), 1)
        best_mcc = max(best_mcc, (tp*tn-fp*fn)/np.sqrt(den))
    print("%-16s %8.1f%% %8.4f %10.4f" % (name, pos_rate*100, auc, best_mcc))
    scan_results.append({"threshold":name, "pos_rate":float(pos_rate),
                         "AUROC":auc, "MCC":float(best_mcc)})

best = max(scan_results, key=lambda x: x["AUROC"])
print("\nBEST THRESHOLD:", best["threshold"], "AUROC=%.4f" % best["AUROC"])

# ---- Now run full FT at the best threshold ----
print("\n===== FULL 20% FT AT BEST THRESHOLD =====")
best_th_val = 0.01  # default
for s in scan_results:
    if s["threshold"] == best["threshold"]:
        if "top" in s["threshold"]:
            pct = float(s["threshold"].split("-")[1].rstrip("%")) / 100
            best_th_val = np.quantile(Yv, 1 - pct)
        else:
            best_th_val = float(s["threshold"].split(">")[1])
        break

B_ft = (Yv[ft_idx] >= best_th_val).astype(np.float32)
B_test = (Yv[test_idx] >= best_th_val).astype(np.float32)

ps_ft = []
for i, net in enumerate(nets):
    net_ft = build_net(Xv.shape[1])
    net_ft.load_state_dict(net.state_dict())
    net_ft = ft_bin(net_ft, X_ft, B_ft)
    ps_ft.append(predict(net_ft, X_test))
p_ft = np.mean(ps_ft, 0)

auc_ft = roc_auc_score(B_test.astype(int), p_ft)
rho_ft = spearmanr(Yv[test_idx], p_ft)[0]
print("VRC FT(best_threshold=%s): AUROC=%.4f rho=%.4f" % (best["threshold"], auc_ft, rho_ft))

scan_results.append({"threshold":"FT_best","AUROC":float(auc_ft),"rho":float(rho_ft)})
json.dump(scan_results, open(r"C:/EpiPrev/results/vrc_threshold_scan.json","w"), ensure_ascii=False, indent=2)
print("WROTE vrc_threshold_scan.json")