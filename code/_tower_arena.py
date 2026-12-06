# -*- coding: utf-8 -*-
"""TOWER BREEDING ARENA: all fusion methods × all viable tower subsets.
INNO law: 2-seed fast screen. Binary AUROC. VRC as fitness metric.
All GPU. Winner advances to full 5-seed run with all 3 datasets."""
import os, json, itertools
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

# ---- available towers (6, all embedded) ----
ALL_TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
EMB = {"hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc",
       "vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc",
       "myimm": r"C:/EpiPrev/data/myimm_embeddings/myimm"}

def load_towers(ds, towers):
    return {t: zsc(ld(os.path.join(EMB[ds],t,"embeddings.npz"))) for t in towers}

Th = load_towers("hfc", ALL_TOWERS)
Tv = load_towers("vrc", ALL_TOWERS)
Tm = load_towers("myimm", ALL_TOWERS)

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)

# bio features (short version)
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

def eval_bin(y_bin, p, tag):
    auc=float(roc_auc_score(y_bin.astype(int), p))
    return {"tag":tag,"AUROC":auc}

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)

def run_vrc_combo(towers, fusion_method, seed=0):
    """Train on hfc with given towers+fusion → FT on 20% VRC → eval 80%."""
    tower_dims = [Th[t].shape[1] for t in towers]
    
    if fusion_method == "concat":
        Xh_f = np.concatenate([Th[t] for t in towers]+[Fh], 1).astype(np.float32)
        Xv_f = np.concatenate([Tv[t] for t in towers]+[Fv], 1).astype(np.float32)
        torch.manual_seed(seed)
        net = build_mlp(Xh_f.shape[1])
        train_bin(net, Xh_f, Bh)
        net_ft = build_mlp(Xv_f.shape[1])
        net_ft.load_state_dict(net.state_dict())
        ft_bin(net_ft, Xv_f[ft_idx_v], Bv[ft_idx_v])
        return eval_bin(Bv[test_idx_v], predict(net_ft, Xv_f[test_idx_v]), f"{'+'  .join(towers[:2])}..._{fusion_method}")
    
    elif fusion_method == "bottleneck":
        class Bott(nn.Module):
            def __init__(self):
                super().__init__()
                self.projs = nn.ModuleList([nn.Linear(d,128) for d in tower_dims])
                self.bio_proj = nn.Linear(Fh.shape[1], 128)
                self.head = nn.Sequential(nn.Linear(128*(len(towers)+1),256),nn.ReLU(),nn.Dropout(0.3),
                                          nn.Linear(256,64),nn.ReLU(),nn.Linear(64,1))
            def forward(self, t_xs, b_x):
                return self.head(torch.cat([p(x) for p,x in zip(self.projs,t_xs)]+[self.bio_proj(b_x)],1))
        
        torch.manual_seed(seed)
        model = Bott().to(DEV)
        opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
        t_h = [torch.tensor(Th[t], device=DEV) for t in towers]
        b_h = torch.tensor(Fh, device=DEV)
        yt = torch.tensor(Bh, dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(200):
            model.train()
            perm = torch.randperm(len(Yh), device=DEV)[:4096]
            F.binary_cross_entropy_with_logits(model([t[perm] for t in t_h], b_h[perm]), yt[perm]).backward()
            opt.step(); sched.step()
        # FT
        opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
        t_v_ft = [torch.tensor(Tv[t][ft_idx_v], device=DEV) for t in towers]
        b_v_ft = torch.tensor(Fv[ft_idx_v], device=DEV)
        yt_v_ft = torch.tensor(Bv[ft_idx_v], dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(80):
            model.train()
            opt.zero_grad()
            F.binary_cross_entropy_with_logits(model(t_v_ft, b_v_ft), yt_v_ft).backward()
            opt.step()
        model.eval()
        t_v_test = [torch.tensor(Tv[t][test_idx_v], device=DEV) for t in towers]
        b_v_test = torch.tensor(Fv[test_idx_v], device=DEV)
        with torch.no_grad():
            p = model(t_v_test, b_v_test).cpu().numpy().ravel()
        return eval_bin(Bv[test_idx_v], expit(np.clip(p,-30,30)), f"{'+'.join(towers[:2])}.._{fusion_method}")
    
    elif fusion_method == "gated":
        class Gated(nn.Module):
            def __init__(self):
                super().__init__()
                self.projs = nn.ModuleList([nn.Linear(d,128) for d in tower_dims])
                self.bio_proj = nn.Linear(Fh.shape[1],128)
                self.gate = nn.Sequential(nn.Linear(128*(len(towers)+1),len(towers)+1),nn.Softmax(dim=1))
                self.head = nn.Sequential(nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1))
            def forward(self, t_xs, b_x):
                feats = [p(x) for p,x in zip(self.projs,t_xs)] + [self.bio_proj(b_x)]
                w = self.gate(torch.cat(feats,1))
                return self.head((torch.stack(feats,1)*w.unsqueeze(2)).sum(1))
        
        torch.manual_seed(seed)
        model = Gated().to(DEV)
        opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
        t_h = [torch.tensor(Th[t], device=DEV) for t in towers]
        b_h = torch.tensor(Fh, device=DEV)
        yt = torch.tensor(Bh, dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(200):
            model.train()
            perm = torch.randperm(len(Yh), device=DEV)[:4096]
            F.binary_cross_entropy_with_logits(model([t[perm] for t in t_h], b_h[perm]), yt[perm]).backward()
            opt.step(); sched.step()
        opt = torch.optim.AdamW(model.parameters(), lr=1e-4)
        t_v_ft = [torch.tensor(Tv[t][ft_idx_v], device=DEV) for t in towers]
        b_v_ft = torch.tensor(Fv[ft_idx_v], device=DEV)
        yt_v_ft = torch.tensor(Bv[ft_idx_v], dtype=torch.float32, device=DEV).view(-1,1)
        for _ in range(80):
            model.train()
            opt.zero_grad()
            F.binary_cross_entropy_with_logits(model(t_v_ft, b_v_ft), yt_v_ft).backward()
            opt.step()
        model.eval()
        t_v_test = [torch.tensor(Tv[t][test_idx_v], device=DEV) for t in towers]
        b_v_test = torch.tensor(Fv[test_idx_v], device=DEV)
        with torch.no_grad():
            p = model(t_v_test, b_v_test).cpu().numpy().ravel()
        return eval_bin(Bv[test_idx_v], expit(np.clip(p,-30,30)), f"{'+'.join(towers[:2])}.._{fusion_method}")

# ===== ARENA: systematic subset × fusion =====
print("===== TOWER BREEDING ARENA =====")
subsets = [
    ALL_TOWERS,  # all 6
    ALL_TOWERS[:5],  # top 5 (no esm2_3B)
    ["esm2_3B","esm2_650M"],  # top-2 from per-tower search
    ["esm2_3B","esm2_650M","prot_t5_xl"],  # top-3
    ["esm2_3B","esm2_650M","prot_t5_xl","ankh_base"],  # top-4
    ["esm2_3B","prot_t5_xl","ankh_base"],  # diversity mix
]
fusion_methods = ["concat", "bottleneck", "gated"]

all_results = []
for towers in subsets:
    for method in fusion_methods:
        r = run_vrc_combo(towers, method, seed=0)
        all_results.append(r)
        print("  %s | %s → AUROC=%.4f" % ("+".join(towers[:3])+"..." if len(towers)>3 else "+".join(towers), method, r["AUROC"]))

# ===== champion =====
best = max(all_results, key=lambda x: x["AUROC"])
print("\n===== CHAMPION =====")
for r in sorted(all_results, key=lambda x: -x["AUROC"])[:5]:
    print("  %-40s AUROC=%.4f" % (r["tag"], r["AUROC"]))
print("WINNER: %s AUROC=%.4f" % (best["tag"], best["AUROC"]))
json.dump(all_results, open(r"C:/EpiPrev/results/tower_arena.json","w"), ensure_ascii=False, indent=2)
print("WROTE tower_arena.json")