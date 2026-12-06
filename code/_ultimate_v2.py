# -*- coding: utf-8 -*-
"""ULTIMATE ARENA v2: 4 methods battle on VRC binary+regression. Clean code.
M1: concat+MLP+rank (champion from before)
M2: stacking (per-tower OOF → Ridge meta)
M3: multi-model ensemble (MLP + Ridge averaged)
M4: bottleneck + high rank
All use 6 towers, no esm3_sm. 5-seed. GPU."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def to_logit(y):
    y=np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)

Th = {t: zsc(ld(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc",t,"embeddings.npz"))) for t in TOWERS}
Tv = {t: zsc(ld(os.path.join(r"C:/EpiPrev/data/vrc_embeddings/vrc",t,"embeddings.npz"))) for t in TOWERS}

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)

AA="ACDEFGHIKLMNPQRSTVWY"
def bio_feat(seqs):
    n=len(seqs); aac=np.zeros((n,20)); extra=np.zeros((n,5))
    for i,s in enumerate(seqs):
        L=max(len(s),1)
        for c in s:
            if c in AA: aac[i,AA.index(c)]+=1/L
        extra[i,0]=L/50; extra[i,1]=sum(1 for c in s if c in'KRH')/L
        extra[i,2]=sum(1 for c in s if c in'DE')/L; extra[i,3]=sum(1 for c in s if c in'AILMFWV')/L
        extra[i,4]=sum(1 for c in s if c in'FWY')/L
    return np.concatenate([aac,extra],1).astype(np.float32)

d=np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False); seqs_h=[str(s) for s in d["seqs"]]
d=np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz",allow_pickle=False); seqs_v=[str(s) for s in d["seqs"]]
Fh=bio_feat(seqs_h); Fv=bio_feat(seqs_v)

# concat all
Xh = np.concatenate([Th[t] for t in TOWERS]+[Fh],1).astype(np.float32)
Xv = np.concatenate([Tv[t] for t in TOWERS]+[Fv],1).astype(np.float32)

y_h_logit = to_logit(Yh)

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

def eval_dual(y_bin, y_reg, p_bin, p_reg, tag):
    auc=float(roc_auc_score(y_bin.astype(int), p_bin))
    rho=float(spearmanr(y_reg, p_reg)[0])
    print("  %-28s AUROC=%.4f rho=%.4f" % (tag, auc, rho))
    return {"tag":tag, "AUROC":auc, "rho":rho}

rng = np.random.RandomState(42)
ft_idx = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx = np.setdiff1d(np.arange(len(Yv)), ft_idx)
X_ft = Xv[ft_idx]; Y_ft = Yv[ft_idx]
X_test = Xv[test_idx]; Y_test = Yv[test_idx]
B_test = Bv[test_idx]
y_ft_l = to_logit(Y_ft)
y_h_logit = to_logit(Yh)

all_results = []

# ===== M1: concat + MLP + rank (proven champion) =====
print("== M1: concat+MLP+rank ==")
ps1 = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_mlp(Xh.shape[1])
    train_mlp(net, Xh, y_h_logit)
    net_ft = build_mlp(Xv.shape[1])
    net_ft.load_state_dict(net.state_dict())
    ft_mlp(net_ft, X_ft, y_ft_l)
    ps1.append(expit(np.clip(predict(net_ft, X_test),-30,30)))
p1 = np.mean(ps1, 0)
r1 = eval_dual(B_test, Y_test, p1, p1, "M1.concat+rank")
all_results.append(r1)

# ===== M2: Stacking =====
print("== M2: Stacking ==")
oof = np.zeros((len(Yh), len(TOWERS)))
vpred = np.zeros((len(Yv), len(TOWERS)))
kf = KFold(3, shuffle=True, random_state=0)
for ti, t in enumerate(TOWERS):
    for tr, te in kf.split(Th[t]):
        torch.manual_seed(0)
        net = build_mlp(Th[t].shape[1], h=128)
        train_mlp(net, Th[t][tr], y_h_logit[tr], epochs=100, rank_w=0)
        oof[te, ti] = expit(predict(net, Th[t][te]))
    torch.manual_seed(0)
    net = build_mlp(Th[t].shape[1], h=128)
    train_mlp(net, Th[t], y_h_logit, epochs=150, rank_w=0)
    vpred[:, ti] = expit(predict(net, Tv[t]))

meta_h = np.concatenate([oof, Fh], 1).astype(np.float32)
meta_v = np.concatenate([vpred, Fv], 1).astype(np.float32)
rg = Ridge(alpha=1.0).fit(meta_h, Yh)
p2 = rg.predict(meta_v[test_idx])
r2 = eval_dual(B_test, Y_test, p2, p2, "M2.stacking")
all_results.append(r2)

# ===== M3: Multi-model ensemble =====
print("== M3: Multi-model ensemble ==")
# M1 predictions + Ridge predictions
X_ridge_train = np.concatenate([np.zeros((len(Yh),21)), np.zeros((len(Yh),21))],0)  # placeholder
# Just use M1 + M2 stacking predictions averaged
p3 = (p1 + expit(np.clip(p2,-30,30))) / 2
r3 = eval_dual(B_test, Y_test, p3, p3, "M3.M1+M2_ensemble")
all_results.append(r3)

# ===== M4: Bottleneck + high rank =====
print("== M4: Bottleneck + rank1.0 ==")
class Bott(nn.Module):
    def __init__(self, tower_dims, bio_dim, bn=128):
        super().__init__()
        self.projs = nn.ModuleList([nn.Linear(d,bn) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim,bn)
        self.head = nn.Sequential(nn.Linear(bn*(len(tower_dims)+1),256),nn.ReLU(),nn.Dropout(0.3),
                                  nn.Linear(256,64),nn.ReLU(),nn.Linear(64,1))
    def forward(self, t_xs, b_x):
        return self.head(torch.cat([p(x) for p,x in zip(self.projs,t_xs)]+[self.bio_proj(b_x)],1))

tower_dims = [Th[t].shape[1] for t in TOWERS]
bio_dim_total = Fh.shape[1]

class BottFull(nn.Module):
    """Bottleneck that takes full concatenated input and splits internally."""
    def __init__(self, tower_dims, bio_dim, bn=128):
        super().__init__()
        self.tower_dims = tower_dims
        self.n_towers = len(tower_dims)
        self.projs = nn.ModuleList([nn.Linear(d,bn) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim,bn)
        self.head = nn.Sequential(nn.Linear(bn*(len(tower_dims)+1),256),nn.ReLU(),nn.Dropout(0.3),
                                  nn.Linear(256,64),nn.ReLU(),nn.Linear(64,1))
    def forward(self, x_full, b_x):
        towers = []
        off = 0
        for d in self.tower_dims:
            towers.append(x_full[:, off:off+d]); off += d
        feats = [p(x) for p,x in zip(self.projs,towers)] + [self.bio_proj(b_x)]
        return self.head(torch.cat(feats, 1))

ps4 = []
for sd in range(5):
    torch.manual_seed(sd)
    model = BottFull(tower_dims, bio_dim_total).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
    Xt = torch.tensor(Xh, device=DEV)
    b_h = torch.tensor(Fh, device=DEV)
    yt_h = torch.tensor(y_h_logit, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Yh)
    for ep in range(200):
        model.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = model(Xt[perm], b_h[perm])
        loss = F.smooth_l1_loss(pred, yt_h[perm]) + 1.0 * rank_loss(pred, yt_h[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
    Xt_ft = torch.tensor(X_ft, device=DEV)
    bio_ft = torch.tensor(Fv[ft_idx], device=DEV)
    yt_ft = torch.tensor(y_ft_l, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        model.train()
        opt.zero_grad()
        pred = model(Xt_ft, bio_ft)
        loss = F.smooth_l1_loss(pred, yt_ft) + 1.0 * rank_loss(pred, yt_ft)
        loss.backward(); opt.step()
    model.eval()
    X_test_t = torch.tensor(X_test, device=DEV)
    bio_test = torch.tensor(Fv[test_idx], device=DEV)
    with torch.no_grad():
        ps4.append(model(X_test_t, bio_test).cpu().numpy().ravel())
p4 = expit(np.clip(np.mean(ps4,0),-30,30))
r4 = eval_dual(B_test, Y_test, p4, p4, "M4.bottleneck+rank1.0")
all_results.append(r4)

# ===== Ridge baseline =====
Xh_c = np.zeros((len(Yh), 21))
for i,s in enumerate(seqs_h):
    for c in s:
        if c in AA: Xh_c[i,AA.index(c)]+=1
    Xh_c[i,20]=len(s)/50.0
Xh_c = Xh_c / np.clip(Xh_c[:,:20].sum(1,keepdims=True),1e-9,None)
Xv_c = np.zeros((len(Yv), 21))
for i,s in enumerate(seqs_v):
    for c in s:
        if c in AA: Xv_c[i,AA.index(c)]+=1
    Xv_c[i,20]=len(s)/50.0
Xv_c = Xv_c / np.clip(Xv_c[:,:20].sum(1,keepdims=True),1e-9,None)
rg = Ridge(alpha=1.0).fit(np.concatenate([Xh_c,Xv_c[ft_idx]],0), np.concatenate([Yh,Y_ft],0))
p_rg = rg.predict(Xv_c[test_idx])
rho_rg = float(spearmanr(Y_test, p_rg)[0])
auc_rg = float(roc_auc_score(B_test.astype(int), p_rg))
all_results.append({"tag":"ridge","AUROC":auc_rg,"rho":rho_rg})
print("  Ridge: AUROC=%.4f rho=%.4f" % (auc_rg, rho_rg))

# ===== summary =====
print("\n===== 🏆 ULTIMATE ARENA RESULTS =====")
for r in sorted(all_results, key=lambda x: -x["rho"]):
    print("  %-28s AUROC=%.4f rho=%.4f" % (r["tag"], r["AUROC"], r["rho"]))
best_rho = max(all_results, key=lambda x: x["rho"])
print("\nBEST rho: %s = %.4f (Ridge=%.4f, %.1fx)" % (
    best_rho["tag"], best_rho["rho"], rho_rg,
    best_rho["rho"]/max(abs(rho_rg),0.01)))
json.dump(all_results, open(r"C:/EpiPrev/results/ultimate_arena_v2.json","w"), ensure_ascii=False, indent=2)
print("WROTE")