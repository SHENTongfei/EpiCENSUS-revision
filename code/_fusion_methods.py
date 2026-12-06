# -*- coding: utf-8 -*-
"""INNO FAST SCREEN: 3 fusion methods vs concat baseline. Binary AUROC. GPU.
1. Gated attention (learnable per-tower sample-level weights)
2. Prediction stacking (per-tower models → meta-learner)
3. Bottleneck projection (128-dim per tower before concat)
All 2-seed fast screen per INNO law."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import KFold
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)

# load per-tower (keep separate for fusion methods)
def load_towers(base):
    return {t: zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS}

Th = load_towers(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Tv = load_towers(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Tm = load_towers(r"C:/EpiPrev/data/myimm_embeddings/myimm")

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

# also concat baseline
Xh_cat = np.concatenate([Th[t] for t in TOWERS]+[Fh],1).astype(np.float32)
Xv_cat = np.concatenate([Tv[t] for t in TOWERS]+[Fv],1).astype(np.float32)
Xm_cat = np.concatenate([Tm[t] for t in TOWERS]+[Fm],1).astype(np.float32)

def build_mlp(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def train_bin(net, X, y, epochs=200, lr=5e-4, batch=4096):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt)
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(n, device=DEV)[:batch]
        F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm]).backward()
        opt.step(); sched.step()
    net.eval()
    return net

def ft_bin(net, X, y, epochs=80, lr=1e-4):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(epochs):
        net.train()
        opt.zero_grad()
        F.binary_cross_entropy_with_logits(net(Xt), yt).backward()
        opt.step(); sched.step()
    net.eval()
    return net

def pred(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

def eval_bin(y_bin, p, tag):
    auc=float(roc_auc_score(y_bin.astype(int), p))
    print("  %-30s AUROC=%.4f"%(tag,auc))
    return {"tag":tag,"AUROC":auc}

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
results = []

# ===== BASELINE: concat =====
print("== BASELINE concat ==")
ps = []
for sd in range(2):
    torch.manual_seed(sd)
    net = build_mlp(Xh_cat.shape[1])
    train_bin(net, Xh_cat, Bh)
    net_ft = build_mlp(Xv_cat.shape[1])
    net_ft.load_state_dict(net.state_dict())
    ft_bin(net_ft, Xv_cat[ft_idx_v], Bv[ft_idx_v])
    ps.append(pred(net_ft, Xv_cat[test_idx_v]))
r = eval_bin(Bv[test_idx_v], np.mean(ps,0), "concat_baseline")
results.append(r)

# ===== METHOD 1: Gated attention fusion =====
print("== METHOD 1: Gated attention ==")
class GatedFusion(nn.Module):
    def __init__(self, tower_dims, bio_dim, h=128):
        super().__init__()
        self.n = len(tower_dims)+1  # +bio
        self.projs = nn.ModuleList([nn.Linear(d,h) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim,h)
        self.gate = nn.Sequential(nn.Linear(h*self.n, self.n), nn.Softmax(dim=1))
        self.head = nn.Sequential(nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1))
    def forward(self, tower_xs, bio_x):
        feats = [proj(x) for proj,x in zip(self.projs,tower_xs)] + [self.bio_proj(bio_x)]
        stacked = torch.stack(feats, 1)  # [B,n,h]
        w = self.gate(torch.cat(feats,1))  # [B,n]
        pooled = (stacked * w.unsqueeze(2)).sum(1)  # [B,h]
        return self.head(pooled)

def train_gated(seed=0):
    torch.manual_seed(seed)
    model = GatedFusion([Th[t].shape[1] for t in TOWERS], Fh.shape[1]).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
    tower_list_h = [torch.tensor(Th[t], device=DEV) for t in TOWERS]
    bio_h = torch.tensor(Fh, device=DEV)
    yt_h = torch.tensor(Bh, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Yh)
    for ep in range(200):
        model.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = model([t[perm] for t in tower_list_h], bio_h[perm])
        F.binary_cross_entropy_with_logits(pred, yt_h[perm]).backward()
        opt.step(); sched.step()
    # FT on VRC
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4, weight_decay=1e-3)
    tower_list_v_ft = [torch.tensor(Tv[t][ft_idx_v], device=DEV) for t in TOWERS]
    bio_v_ft = torch.tensor(Fv[ft_idx_v], device=DEV)
    yt_v_ft = torch.tensor(Bv[ft_idx_v], dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        model.train()
        opt.zero_grad()
        pred = model(tower_list_v_ft, bio_v_ft)
        F.binary_cross_entropy_with_logits(pred, yt_v_ft).backward()
        opt.step()
    model.eval()
    tower_list_v_test = [torch.tensor(Tv[t][test_idx_v], device=DEV) for t in TOWERS]
    bio_v_test = torch.tensor(Fv[test_idx_v], device=DEV)
    with torch.no_grad():
        p = model(tower_list_v_test, bio_v_test).cpu().numpy().ravel()
    return p

ps_g = []
for sd in range(2):
    ps_g.append(train_gated(sd))
r = eval_bin(Bv[test_idx_v], np.mean(ps_g,0), "gated_attention")
results.append(r)

# ===== METHOD 2: Prediction stacking =====
print("== METHOD 2: Prediction stacking ==")
# Step 1: train per-tower model on hfc → predict hfc OOF + VRC full
tower_preds_h = np.zeros((len(Yh), len(TOWERS)))
tower_preds_v = np.zeros((len(Yv), len(TOWERS)))
for ti, t in enumerate(TOWERS):
    Xh_t = Th[t]; Xv_t = Tv[t]
    kf = KFold(3, shuffle=True, random_state=0)
    oof = np.zeros(len(Yh))
    for tr, te in kf.split(Xh_t):
        torch.manual_seed(0)
        net = build_mlp(Xh_t.shape[1], h=128)
        train_bin(net, Xh_t[tr], Bh[tr], epochs=100)
        oof[te] = expit(pred(net, Xh_t[te]))
    tower_preds_h[:, ti] = oof
    # full model for VRC predictions
    torch.manual_seed(0)
    net = build_mlp(Xh_t.shape[1], h=128)
    train_bin(net, Xh_t, Bh, epochs=150)
    tower_preds_v[:, ti] = expit(pred(net, Xv_t))
print("  per-tower OOF + VRC preds done")

# Step 2: meta-learner on tower predictions + bio
meta_h = np.concatenate([tower_preds_h, Fh], 1).astype(np.float32)
meta_v = np.concatenate([tower_preds_v, Fv], 1).astype(np.float32)
ps_stack = []
for sd in range(2):
    torch.manual_seed(sd)
    net = build_mlp(meta_h.shape[1], h=64)
    train_bin(net, meta_h, Bh, epochs=150)
    net_ft = build_mlp(meta_v.shape[1], h=64)
    net_ft.load_state_dict(net.state_dict())
    ft_bin(net_ft, meta_v[ft_idx_v], Bv[ft_idx_v])
    ps_stack.append(pred(net_ft, meta_v[test_idx_v]))
r = eval_bin(Bv[test_idx_v], np.mean(ps_stack,0), "prediction_stacking")
results.append(r)

# ===== METHOD 3: Bottleneck projection =====
print("== METHOD 3: Bottleneck projection ==")
class BottleneckFusion(nn.Module):
    def __init__(self, tower_dims, bio_dim, bottleneck=128):
        super().__init__()
        self.projs = nn.ModuleList([nn.Linear(d, bottleneck) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim, bottleneck)
        d_total = bottleneck * (len(tower_dims)+1)
        self.head = nn.Sequential(
            nn.Linear(d_total, 256), nn.ReLU(), nn.Dropout(0.3),
            nn.Linear(256, 64), nn.ReLU(), nn.Linear(64, 1))
    def forward(self, tower_xs, bio_x):
        feats = [proj(x) for proj,x in zip(self.projs,tower_xs)] + [self.bio_proj(bio_x)]
        return self.head(torch.cat(feats, 1))

def train_bottleneck(seed=0):
    torch.manual_seed(seed)
    model = BottleneckFusion([Th[t].shape[1] for t in TOWERS], Fh.shape[1]).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
    tower_list_h = [torch.tensor(Th[t], device=DEV) for t in TOWERS]
    bio_h = torch.tensor(Fh, device=DEV)
    yt_h = torch.tensor(Bh, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Yh)
    for ep in range(200):
        model.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = model([t[perm] for t in tower_list_h], bio_h[perm])
        F.binary_cross_entropy_with_logits(pred, yt_h[perm]).backward()
        opt.step(); sched.step()
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
    tower_v_ft = [torch.tensor(Tv[t][ft_idx_v], device=DEV) for t in TOWERS]
    bio_v_ft = torch.tensor(Fv[ft_idx_v], device=DEV)
    yt_v_ft = torch.tensor(Bv[ft_idx_v], dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        model.train()
        opt.zero_grad()
        F.binary_cross_entropy_with_logits(model(tower_v_ft, bio_v_ft), yt_v_ft).backward()
        opt.step()
    model.eval()
    tower_v_test = [torch.tensor(Tv[t][test_idx_v], device=DEV) for t in TOWERS]
    bio_v_test = torch.tensor(Fv[test_idx_v], device=DEV)
    with torch.no_grad():
        p = model(tower_v_test, bio_v_test).cpu().numpy().ravel()
    return p

ps_b = []
for sd in range(2):
    ps_b.append(train_bottleneck(sd))
r = eval_bin(Bv[test_idx_v], np.mean(ps_b,0), "bottleneck_fusion")
results.append(r)

# ===== summary =====
print("\n===== FUSION METHOD COMPARISON =====")
for r in results:
    print("  %-30s AUROC=%.4f" % (r["tag"], r["AUROC"]))
best = max(results, key=lambda x: x["AUROC"])
print("BEST:", best["tag"], "AUROC=%.4f" % best["AUROC"])
json.dump(results, open(r"C:/EpiPrev/results/fusion_methods.json","w"), ensure_ascii=False, indent=2)
print("WROTE fusion_methods.json")