# -*- coding: utf-8 -*-
"""INNO screen: 4 improvements that don't need esm3_sm. 6-tower, binary, GPU.
1. Architecture ensemble (MLP + FeatureTransformer averaged)
2. Domain-invariant feature selection (remove top-10% most domain-specific dims)
3. Binary domain curriculum (MyImm FT → VRC FT progressive)
4. Combined 1+2+3
vs current baseline (6-tower MLP binary 20% FT)."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)

def load_fusion(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

Xh = load_fusion(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm = load_fusion(r"C:/EpiPrev/data/myimm_embeddings/myimm")
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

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
Xh_full=np.concatenate([Xh,Fh],1).astype(np.float32)
Xv_full=np.concatenate([Xv,Fv],1).astype(np.float32)
Xm_full=np.concatenate([Xm,Fm],1).astype(np.float32)
print("6-tower: hfc=%s VRC=%s MyImm=%s"%(Xh_full.shape,Xv_full.shape,Xm_full.shape))

# binary targets
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)  # VRC threshold
Bm = (Ym >= np.quantile(Ym, 0.80)).astype(np.float32)

def build_mlp(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

class FeatureTransformerHead(nn.Module):
    def __init__(self, d_in, h=128, n_heads=4, drop=0.3):
        super().__init__()
        self.proj = nn.Linear(d_in, h)
        self.cls = nn.Parameter(torch.randn(1,1,h))
        enc = nn.TransformerEncoderLayer(d_model=h,nhead=n_heads,
                                          dim_feedforward=h*2,dropout=drop,batch_first=True)
        self.trans = nn.TransformerEncoder(enc, num_layers=2)
        self.head = nn.Sequential(nn.LayerNorm(h),nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1))
    def forward(self, x):
        tok = self.proj(x).unsqueeze(1)  # [B,1,h]
        cls = self.cls.expand(x.size(0),-1,-1)
        out = self.trans(torch.cat([cls,tok],1))
        return self.head(out[:,0])

def train_binary(net, X, y, epochs=200, lr=5e-4, batch=4096):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt)
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(n, device=DEV)[:batch]
        pred = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def train_binary_ft(net, X_ft, y_ft, epochs=80, lr=1e-4):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X_ft, device=DEV); yt = torch.tensor(y_ft, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(epochs):
        net.train()
        opt.zero_grad()
        F.binary_cross_entropy_with_logits(net(Xt), yt).backward()
        opt.step(); sched.step()
    net.eval()
    return net

def predict(net, X):
    net.eval()
    with torch.no_grad():
        return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

def eval_binary(y_bin, p, tag):
    auc=float(roc_auc_score(y_bin.astype(int), p))
    print("  %-36s AUROC=%.4f"%(tag,auc))
    return {"tag":tag,"AUROC":auc}

rng = np.random.RandomState(42)
results = []
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)

# ===== BASELINE: MLP only =====
print("== baseline: MLP binary ==")
ps = []
for sd in range(3):
    torch.manual_seed(sd)
    net = build_mlp(Xh_full.shape[1])
    train_binary(net, Xh_full, Bh)
    net_ft = build_mlp(Xv_full.shape[1])
    net_ft.load_state_dict(net.state_dict())
    train_binary_ft(net_ft, Xv_full[ft_idx_v], Bv[ft_idx_v])
    ps.append(predict(net_ft, Xv_full[test_idx_v]))
r = eval_binary(Bv[test_idx_v], np.mean(ps,0), "baseline_MLP")
results.append(r)

# ===== IMPROVEMENT 1: Architecture ensemble (MLP + FeatureTrans) =====
print("== +1: Architecture ensemble ==")
ps_mlp = []
ps_ft = []
for sd in range(3):
    torch.manual_seed(sd)
    mlp = build_mlp(Xh_full.shape[1])
    train_binary(mlp, Xh_full, Bh)
    mlp_ft = build_mlp(Xv_full.shape[1])
    mlp_ft.load_state_dict(mlp.state_dict())
    train_binary_ft(mlp_ft, Xv_full[ft_idx_v], Bv[ft_idx_v])
    ps_mlp.append(predict(mlp_ft, Xv_full[test_idx_v]))
    
    ft = FeatureTransformerHead(Xh_full.shape[1]).to(DEV)
    train_binary(ft, Xh_full, Bh)
    ft_ft = FeatureTransformerHead(Xv_full.shape[1]).to(DEV)
    ft_ft.load_state_dict(ft.state_dict())
    train_binary_ft(ft_ft, Xv_full[ft_idx_v], Bv[ft_idx_v])
    ps_ft.append(predict(ft_ft, Xv_full[test_idx_v]))

p_mlp = np.mean(ps_mlp, 0)
p_ft = np.mean(ps_ft, 0)
p_ens = (p_mlp + p_ft) / 2  # simple average of probabilities
r = eval_binary(Bv[test_idx_v], p_ens, "arch_ensemble(mlp+ft)")
results.append(r)
r = eval_binary(Bv[test_idx_v], p_ft, "FeatureTrans_alone")
results.append(r)

# ===== IMPROVEMENT 2: Domain-invariant feature selection =====
print("== +2: Domain-invariant feature selection ==")
# remove features with highest hfc-vs-VRC mean shift
shift = np.abs(Xh_full.mean(0) - Xv_full.mean(0)) / (Xh_full.std(0) + Xv_full.std(0) + 1e-8)
keep_mask = shift <= np.quantile(shift, 0.90)  # remove top-10% shifted features
print("  keep %d/%d features" % (keep_mask.sum(), len(keep_mask)))
Xh_sel = Xh_full[:, keep_mask]
Xv_sel = Xv_full[:, keep_mask]
ps_sel = []
for sd in range(3):
    torch.manual_seed(sd)
    net = build_mlp(Xh_sel.shape[1])
    train_binary(net, Xh_sel, Bh)
    net_ft = build_mlp(Xv_sel.shape[1])
    net_ft.load_state_dict(net.state_dict())
    train_binary_ft(net_ft, Xv_sel[ft_idx_v], Bv[ft_idx_v])
    ps_sel.append(predict(net_ft, Xv_sel[test_idx_v]))
r = eval_binary(Bv[test_idx_v], np.mean(ps_sel,0), "domain_invariant_select")
results.append(r)

# ===== IMPROVEMENT 3: Binary domain curriculum (MyImm → VRC) =====
print("== +3: Binary domain curriculum ==")
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
ps_curr = []
for sd in range(3):
    torch.manual_seed(sd)
    net = build_mlp(Xh_full.shape[1])
    train_binary(net, Xh_full, Bh)
    # Stage 1: FT on MyImm
    net = train_binary_ft(net, Xm_full[ft_idx_m], Bm[ft_idx_m], epochs=40)
    # Stage 2: FT on VRC
    net = train_binary_ft(net, Xv_full[ft_idx_v], Bv[ft_idx_v], epochs=80)
    ps_curr.append(predict(net, Xv_full[test_idx_v]))
r = eval_binary(Bv[test_idx_v], np.mean(ps_curr,0), "domain_curriculum_binary")
results.append(r)

# ===== IMPROVEMENT 4: Combined 1+2+3 =====
print("== +4: Combined (arch_ens + feat_select + curriculum) ==")
Xh_sel2 = Xh_full[:, keep_mask]
Xv_sel2 = Xv_full[:, keep_mask]
Xm_sel2 = Xm_full[:, keep_mask]
ps_combo = []
for sd in range(3):
    torch.manual_seed(sd)
    # MLP on selected features
    mlp = build_mlp(Xh_sel2.shape[1])
    train_binary(mlp, Xh_sel2, Bh)
    # FT MyImm (curriculum stage 1)
    mlp = train_binary_ft(mlp, Xm_sel2[ft_idx_m], Bm[ft_idx_m], epochs=40)
    # FT VRC (curriculum stage 2)
    mlp = train_binary_ft(mlp, Xv_sel2[ft_idx_v], Bv[ft_idx_v], epochs=80)
    ps_combo.append(predict(mlp, Xv_sel2[test_idx_v]))
    
    # FeatureTrans on selected features
    ft = FeatureTransformerHead(Xh_sel2.shape[1]).to(DEV)
    train_binary(ft, Xh_sel2, Bh)
    ft = train_binary_ft(ft, Xm_sel2[ft_idx_m], Bm[ft_idx_m], epochs=40)
    ft = train_binary_ft(ft, Xv_sel2[ft_idx_v], Bv[ft_idx_v], epochs=80)
    ps_combo.append(predict(ft, Xv_sel2[test_idx_v]))
    
    # MyImm regression predictions as ensemble members
    # (already have from above)
r = eval_binary(Bv[test_idx_v], np.mean(ps_combo,0), "combined_all")
results.append(r)

# ===== summary =====
print("\n===== INNO SCREEN RESULTS =====")
for r in results:
    print("  %-36s AUROC=%.4f" % (r["tag"], r["AUROC"]))
best = max(results, key=lambda x: x["AUROC"])
print("BEST:", best["tag"], "AUROC=%.4f" % best["AUROC"])
print("IMPROVEMENT vs baseline: %+.4f" % (best["AUROC"] - results[0]["AUROC"]))
json.dump(results, open(r"C:/EpiPrev/results/inno_binary_screen.json","w"), ensure_ascii=False, indent=2)
print("WROTE inno_binary_screen.json")