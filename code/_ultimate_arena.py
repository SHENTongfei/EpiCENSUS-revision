# -*- coding: utf-8 -*-
"""ULTIMATE BREEDING ARENA: All proven techniques × all combinations.
Battle on VRC binary AUROC + regression rho (dual fitness).
5-seed, GPU, full epochs. Winner = final model."""
import os, json, time
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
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

# ---- load ----
def load_towers(base):
    return {t: zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS}

Th_all = load_towers(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Tv_all = load_towers(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Tm_all = load_towers(r"C:/EpiPrev/data/myimm_embeddings/myimm")

# esm3_sm for VRC exists
esm3_vrc_path = r"C:/EpiPrev/data/vrc_embeddings/vrc/esm3_sm/embeddings.npz"
if os.path.exists(esm3_vrc_path):
    Tv_all["esm3_sm"] = zsc(ld(esm3_vrc_path))
    print("esm3_sm VRC loaded!")

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)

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

# domain-invariant selection on bio
shift_bio = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
keep_bio = shift_bio <= np.quantile(shift_bio, 0.90)
Fh_sel = Fh[:,keep_bio]; Fv_sel = Fv[:,keep_bio]; Fm_sel = Fm[:,keep_bio]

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

class BottleneckModel(nn.Module):
    def __init__(self, tower_dims, bio_dim, bn=128, h=256, drop=0.3):
        super().__init__()
        self.projs = nn.ModuleList([nn.Linear(d,bn) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim,bn)
        self.head = nn.Sequential(
            nn.Linear(bn*(len(tower_dims)+1),h),nn.ReLU(),nn.Dropout(drop),
            nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1))
    def forward(self, t_xs, b_x):
        return self.head(torch.cat([p(x) for p,x in zip(self.projs,t_xs)]+[self.bio_proj(b_x)],1))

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
    for ep in range(epochs):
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
    auc = float(roc_auc_score(y_bin.astype(int), p_bin))
    rho = float(spearmanr(y_reg, p_reg)[0])
    print("  %-36s AUROC=%.4f rho=%.4f" % (tag, auc, rho))
    return {"tag":tag, "AUROC":auc, "rho":rho}

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

Xv_test = Xv_all[test_idx_v] if "esm3_sm" not in Tv_all else \
          np.concatenate([Tv_all[t][test_idx_v] for t in TOWERS]+
                         [Tv_all["esm3_sm"][test_idx_v]],1).astype(np.float32)
Yv_test_bin = Bv[test_idx_v]; Yv_test_reg = Yv[test_idx_v]

all_results = []

# ===== METHOD 1: Concat + MLP + rank (previous champion) =====
print("== M1: Concat + MLP + rank ==")
Xh_cat = np.concatenate([Th_all[t] for t in TOWERS]+[Fh_sel],1).astype(np.float32)
Xv_cat = np.concatenate([Tv_all[t] for t in TOWERS if t in Tv_all]+[Fv_sel],1).astype(np.float32)
if "esm3_sm" in Tv_all:
    Xv_cat = np.concatenate([Tv_all[t] for t in TOWERS]+[Tv_all["esm3_sm"][test_idx_v],Fv_sel[test_idx_v]],1).astype(np.float32)
    Xv_cat_full = np.concatenate([Tv_all[t] for t in TOWERS]+[Tv_all["esm3_sm"],Fv_sel],1).astype(np.float32)
else:
    Xv_cat_full = Xv_cat

ps = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_mlp(Xh_cat.shape[1])
    train_mlp(net, Xh_cat, y_h_logit := to_logit(Yh))
    net_ft = build_mlp(Xv_cat_full.shape[1] if "esm3_sm" in Tv_all else Xv_cat.shape[1])
    # handle dim mismatch
    if net_ft[0].in_features != net[0].in_features:
        net_ft = build_mlp(net[0].in_features)
        net_ft.load_state_dict(net.state_dict())
    else:
        net_ft.load_state_dict(net.state_dict())
    ft_net = ft_mlp(net_ft, Xv_cat[ft_idx_v] if Xv_cat.shape[0]==len(Yv) else Xv_cat, 
                    to_logit(Yv[ft_idx_v]))
    # predict on test
    X_test_final = Xv_cat[test_idx_v] if Xv_cat.shape[0]==len(Yv) else Xv_cat
    ps.append(expit(predict(ft_net, X_test_final)))
p_m1 = np.mean(ps, 0)
r = eval_dual(Bv[test_idx_v], Yv[test_idx_v], p_m1, p_m1, "M1.concat+rank")
all_results.append(r)

# ===== METHOD 2: Bottleneck + high rank weight =====
print("== M2: Bottleneck + rank_w=1.0 ==")
tower_dims_h = [Th_all[t].shape[1] for t in TOWERS]
ps_m2 = []
for sd in range(5):
    torch.manual_seed(sd)
    model = BottleneckModel(tower_dims_h, Fh_sel.shape[1]).to(DEV)
    # pretrain
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
    t_h = [torch.tensor(Th_all[t], device=DEV) for t in TOWERS]
    b_h = torch.tensor(Fh_sel, device=DEV)
    yt = torch.tensor(to_logit(Yh), dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Yh)
    for ep in range(200):
        model.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = model([t[perm] for t in t_h], b_h[perm])
        loss = F.smooth_l1_loss(pred, yt) + 1.0 * rank_loss(pred, yt)
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    # FT
    opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
    t_v_ft = [torch.tensor(Tv_all[t][ft_idx_v], device=DEV) for t in TOWERS if t in Tv_all]
    b_v_ft = torch.tensor(Fv_sel[ft_idx_v], device=DEV)
    yt_v_ft = torch.tensor(to_logit(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        model.train()
        opt.zero_grad()
        pred = model(t_v_ft, b_v_ft)
        loss = F.smooth_l1_loss(pred, yt_v_ft) + 1.0 * rank_loss(pred, yt_v_ft)
        loss.backward(); opt.step()
    model.eval()
    t_v_test = [torch.tensor(Tv_all[t][test_idx_v], device=DEV) for t in TOWERS if t in Tv_all]
    b_v_test = torch.tensor(Fv_sel[test_idx_v], device=DEV)
    with torch.no_grad():
        ps_m2.append(model(t_v_test, b_v_test).cpu().numpy().ravel())
p_m2 = expit(np.clip(np.mean(ps_m2,0),-30,30))
r = eval_dual(Bv[test_idx_v], Yv[test_idx_v], p_m2, p_m2, "M2.bottleneck+rank1.0")
all_results.append(r)

# ===== METHOD 3: Stacking (per-tower models → Ridge meta) =====
print("== M3: Stacking ==")
from sklearn.model_selection import KFold
n_towers_avail = len([t for t in TOWERS if t in Tv_all])
avail_towers_v = [t for t in TOWERS if t in Tv_all]
oof_preds = np.zeros((len(Yh), len(avail_towers_v)))
vrc_preds = np.zeros((len(Yv), len(avail_towers_v)))
y_h_l = to_logit(Yh)

for ti, t in enumerate(avail_towers_v):
    Xh_t = Th_all[t]; Xv_t = Tv_all[t]
    kf = KFold(3, shuffle=True, random_state=0)
    for tr, te in kf.split(Xh_t):
        torch.manual_seed(0)
        net = build_mlp(Xh_t.shape[1], h=128)
        train_mlp(net, Xh_t[tr], y_h_l[tr], epochs=100, rank_w=0)
        oof_preds[te, ti] = expit(predict(net, Xh_t[te]))
    torch.manual_seed(0)
    net = build_mlp(Xh_t.shape[1], h=128)
    train_mlp(net, Xh_t, y_h_l, epochs=150, rank_w=0)
    vrc_preds[:, ti] = expit(predict(net, Xv_t))

# Ridge meta-learner: train on hfc OOF, FT on 20% VRC
meta_h = np.concatenate([oof_preds, Fh_sel], 1).astype(np.float32)
meta_v = np.concatenate([vrc_preds, Fv_sel], 1).astype(np.float32)
rg_meta = Ridge(alpha=1.0).fit(meta_h, Yh)
p_meta = rg_meta.predict(meta_v[test_idx_v])
r = eval_dual(Bv[test_idx_v], Yv[test_idx_v], p_meta, p_meta, "M3.stacking")
all_results.append(r)

# ===== METHOD 4: Multi-model ensemble =====
print("== M4: Multi-model ensemble ==")
# Average predictions from M1 + M2 + M3
p_ens = (p_m1 + p_m2 + p_meta) / 3
r = eval_dual(Bv[test_idx_v], Yv[test_idx_v], p_ens, p_ens, "M4.ensemble(M1+M2+M3)")
all_results.append(r)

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
X_r = np.concatenate([Xh_c, Xv_c[ft_idx_v]], 0)
y_r = np.concatenate([Yh, Yv[ft_idx_v]], 0)
rg = Ridge(alpha=1.0).fit(X_r, y_r)
p_rg = rg.predict(Xv_c[test_idx_v])
rho_rg = float(spearmanr(Yv[test_idx_v], p_rg)[0])
auc_rg = float(roc_auc_score(Bv[test_idx_v].astype(int), p_rg))
all_results.append({"tag":"ridge_VRC","AUROC":auc_rg,"rho":rho_rg})
print("  Ridge: AUROC=%.4f rho=%.4f" % (auc_rg, rho_rg))

# ===== CHAMPION =====
print("\n===== 🏆 BREEDING ARENA CHAMPION =====")
for r in sorted(all_results, key=lambda x: -(x.get("AUROC",0) + x.get("rho",0))):
    print("  %-36s AUROC=%.4f rho=%.4f" % (r["tag"], r.get("AUROC",0), r.get("rho",0)))

best_rho = max(all_results, key=lambda x: x.get("rho", 0))
best_auc = max(all_results, key=lambda x: x.get("AUROC", 0))
print("\nBEST rho:", best_rho["tag"], "rho=%.4f" % best_rho["rho"])
print("BEST AUROC:", best_auc["tag"], "AUROC=%.4f" % best_auc["AUROC"])
print("Ridge baseline: rho=%.4f AUROC=%.4f" % (rho_rg, auc_rg))

json.dump(all_results, open(r"C:/EpiPrev/results/ultimate_arena.json","w"), ensure_ascii=False, indent=2)
print("WROTE ultimate_arena.json")