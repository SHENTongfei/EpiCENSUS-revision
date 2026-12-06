# -*- coding: utf-8 -*-
"""VRC FINAL FIX: Two genuinely new approaches:
A. log(1+count) target (fixes extreme skew properly)
B. PLM predictions as additional features for Ridge (stacking)
Both 5-seed, GPU, 20% FT."""
import os, json, csv
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import Ridge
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

# ---- load VRC raw counts (not normalized!) ----
VRC_CSV = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/VRC_reactivity_validation.csv"
import csv
rows = list(csv.DictReader(open(VRC_CSV, encoding="utf-8")))
rc = np.array([int(r["reactive samples"]) for r in rows])
seqs_v = [r["u_pep_id"].split("_",2)[-1] for r in rows]
n_total = int(rc.max())  # 953
print("VRC counts: n=%d max=%d mean=%.1f" % (len(rc), rc.max(), rc.mean()))

# ---- multiple target representations ----
Y_fraction = rc / n_total
Yv = Y_fraction  # alias
Y_logcount = np.log1p(rc).astype(np.float32)  # log(1+count): 0→0, 953→6.86
Y_sqrt = np.sqrt(rc / n_total).astype(np.float32)  # sqrt: less extreme than raw
Y_rank = (np.argsort(np.argsort(rc)) / len(rc)).astype(np.float32)  # percentile rank

print("target distributions:")
for name, y in [("fraction", Y_fraction), ("log1p_count", Y_logcount), ("sqrt_frac", Y_sqrt), ("rank", Y_rank)]:
    print("  %-12s mean=%.3f std=%.3f skew≈%.2f" % (name, y.mean(), y.std(),
          float(np.mean((y - y.mean())**3) / max(y.std()**3, 1e-9))))

# hfc targets
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
y_h_logit = to_logit = np.clip(Yh,1e-4,1-1e-4)
y_h_logit = np.log(y_h_logit/(1-y_h_logit)).astype(np.float32)
y_h_log1p = np.log1p(Yh * n_total).astype(np.float32)  # approximate count → log1p

def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)

def build_mlp(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def train_mlp(net, X, y, epochs=200, lr=5e-4, rank_w=0.3):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt)
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = net(Xt[perm])
        loss = F.smooth_l1_loss(pred, yt[perm]) + rank_w * rank_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def ft_mlp(net, X, y, epochs=80, lr=1e-4, rank_w=0.5):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(epochs):
        net.train()
        opt.zero_grad()
        pred = net(Xt)
        loss = F.smooth_l1_loss(pred, yt) + rank_w * rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def predict(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

rng = np.random.RandomState(42)
ft_idx = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx = np.setdiff1d(np.arange(len(Yv)), ft_idx)
X_ft = Xv[ft_idx]; X_test = Xv[test_idx]
Y_ft_frac = Y_fraction[ft_idx]; Y_test_frac = Y_fraction[test_idx]

all_results = []

# ===== A: log(1+count) target =====
print("\n== A: log(1+count) target ==")
y_h_log1p = np.log1p(Yh * 439).astype(np.float32)  # hfc has ~439 samples
y_v_log1p = np.log1p(rc).astype(np.float32)

# pretrain on hfc log1p
ps_A = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_mlp(Xh.shape[1])
    train_mlp(net, Xh, y_h_log1p, rank_w=0.3)
    # FT on 20% VRC log1p
    net_ft = build_mlp(Xv.shape[1])
    net_ft.load_state_dict(net.state_dict())
    y_v_ft_log1p = np.log1p(rc[ft_idx]).astype(np.float32)
    ft_mlp(net_ft, X_ft, y_v_ft_log1p, rank_w=0.5)
    # predict log1p → convert back to approximate fraction for rho evaluation
    p_log = predict(net_ft, X_test)
    p_frac_approx = np.expm1(np.clip(p_log, 0, 7)) / n_total  # inverse log1p
    all_results.append({})
    # evaluate rho against true fraction
    rho = spearmanr(Y_fraction[test_idx], p_log)[0]
    all_results[-1] = {"tag":"A.log1p_count","rho":float(rho)}
    ps_A.append(p_log)
p_A = np.mean(ps_A, 0)
rho_A = spearmanr(Y_fraction[test_idx], p_A)[0]
all_results[-1]["rho"] = float(rho_A)
print("  A.log1p_count: rho=%.4f" % rho_A)

# ===== B: PLM preds as features for Ridge stacking =====
print("\n== B: PLM preds as features for Ridge stacking ==")
# train PLM on hfc → get OOF preds for hfc + direct preds for VRC
from sklearn.model_selection import KFold
oof_plm = np.zeros((len(Yh), 1))
kf = KFold(3, shuffle=True, random_state=0)
for tr, te in kf.split(Xh):
    torch.manual_seed(0)
    net = build_mlp(Xh.shape[1], h=128)
    train_mlp(net, Xh[tr], y_h_logit[tr], epochs=100, rank_w=0.3)
    oof_plm[te, 0] = expit(predict(net, Xh[te]))

# full model → VRC preds
torch.manual_seed(0)
net_full = build_mlp(Xh.shape[1], h=128)
train_mlp(net_full, Xh, y_h_logit, epochs=150, rank_w=0.3)
plm_vrc = expit(predict(net_full, Xv))

# stack: composition + PLM preds → Ridge → FT 20%
d_h = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs_h = [str(s) for s in d_h["seqs"]]
AA = "ACDEFGHIKLMNPQRSTVWY"
def comp(seqs):
    X = np.zeros((len(seqs), 21))
    for i,s in enumerate(seqs):
        for c in s:
            if c in AA: X[i,AA.index(c)]+=1
        X[i,20]=len(s)/50
    return X / np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None)

Xh_comp = comp(seqs_h); Xv_comp = comp(seqs_v)
# add PLM OOF as feature
stack_h = np.concatenate([Xh_comp, oof_plm], 1).astype(np.float32)
stack_v = np.concatenate([Xv_comp, plm_vrc.reshape(-1,1)], 1).astype(np.float32)

# Ridge trained on hfc stack + 20% VRC stack → predict 80%
X_r = np.concatenate([stack_h, stack_v[ft_idx]], 0)
y_r = np.concatenate([Yh, Y_fraction[ft_idx]], 0)
rg = Ridge(alpha=1.0).fit(X_r, y_r)
p_stacking = rg.predict(stack_v[test_idx])
rho_stacking = spearmanr(Y_fraction[test_idx], p_stacking)[0]
all_results.append({"tag":"B.stacking","rho":float(rho_stacking)})
print("  B.stacking: rho=%.4f" % rho_stacking)

# ===== C: combined A+B =====
# use PLM FT preds + Ridge stacking preds, average
p_A_frac = np.expm1(np.clip(p_A, 0, 7)) / n_total
p_combined = (p_A_frac + p_stacking) / 2
rho_C = spearmanr(Y_fraction[test_idx], p_combined)[0]
all_results.append({"tag":"C.combined_A+B","rho":float(rho_C)})
print("  C.combined_A+B: rho=%.4f" % rho_C)

# ===== Ridge baseline =====
Xh_comp_base = comp(seqs_h); Xv_comp_base = comp(seqs_v)
X_r = np.concatenate([Xh_comp_base, Xv_comp_base[ft_idx]], 0)
y_r = np.concatenate([Yh, Y_fraction[ft_idx]], 0)
rg = Ridge(alpha=1.0).fit(X_r, y_r)
p_rg = rg.predict(Xv_comp_base[test_idx])
rho_rg = spearmanr(Y_fraction[test_idx], p_rg)[0]
all_results.append({"tag":"ridge_baseline","rho":float(rho_rg)})
print("  ridge_baseline: rho=%.4f" % rho_rg)

# ===== summary =====
print("\n===== VRC NEW APPROACHES =====")
for r in all_results:
    print("  %-24s rho=%.4f" % (r["tag"], r["rho"]))
best = max(all_results, key=lambda x: x["rho"])
print("BEST:", best["tag"], "rho=%.4f" % best["rho"])
print("vs Ridge baseline %.4f: %.1fx" % (rho_rg, best["rho"]/max(abs(rho_rg),0.01)))
json.dump(all_results, open(r"C:/EpiPrev/results/vrc_new_approaches.json","w"), ensure_ascii=False, indent=2)
print("WROTE")