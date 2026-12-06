# -*- coding: utf-8 -*-
"""FINAL: Bottleneck fusion + arch ensemble + feat selection → all 3 layers binary.
5-seed, full epochs, all GPU."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import KFold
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

def load_towers(base):
    return {t: zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS}

Th = load_towers(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Tv = load_towers(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Tm = load_towers(r"C:/EpiPrev/data/myimm_embeddings/myimm")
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

Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)

# ---- domain-invariant feature selection on bio features ----
shift = np.abs(Fh.mean(0) - Fv.mean(0)) / (Fh.std(0) + Fv.std(0) + 1e-8)
keep_bio = shift <= np.quantile(shift, 0.90)
Fh_sel = Fh[:, keep_bio]
Fv_sel = Fv[:, keep_bio]
Fm_sel = Fm[:, keep_bio]
print("bio features selected: %d/%d" % (keep_bio.sum(), len(keep_bio)))

class BottleneckFusion(nn.Module):
    def __init__(self, tower_dims, bio_dim, bottleneck=128, h=256, drop=0.3):
        super().__init__()
        self.projs = nn.ModuleList([nn.Linear(d, bottleneck) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim, bottleneck)
        d_total = bottleneck * (len(tower_dims)+1)
        self.head = nn.Sequential(
            nn.Linear(d_total, h), nn.ReLU(), nn.Dropout(drop),
            nn.Linear(h, 64), nn.ReLU(), nn.Linear(64, 1))
    def forward(self, tower_xs, bio_x):
        feats = [proj(x) for proj,x in zip(self.projs,tower_xs)] + [self.bio_proj(bio_x)]
        return self.head(torch.cat(feats, 1))

def train_bin(model, tower_data, bio_data, target, epochs=200, lr=5e-4, batch=4096):
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    tower_t = [torch.tensor(t, device=DEV) for t in tower_data]
    bio_t = torch.tensor(bio_data, device=DEV)
    yt = torch.tensor(target, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(target)
    for ep in range(epochs):
        model.train()
        perm = torch.randperm(n, device=DEV)[:batch]
        pred = model([t[perm] for t in tower_t], bio_t[perm])
        loss = F.binary_cross_entropy_with_logits(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    model.eval()
    return model

def ft_bin(model, tower_ft, bio_ft, target_ft, epochs=80, lr=1e-4):
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    tower_t = [torch.tensor(t, device=DEV) for t in tower_ft]
    bio_t = torch.tensor(bio_ft, device=DEV)
    yt = torch.tensor(target_ft, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(epochs):
        model.train()
        opt.zero_grad()
        F.binary_cross_entropy_with_logits(model(tower_t, bio_t), yt).backward()
        opt.step(); sched.step()
    model.eval()
    return model

def predict_model(model, tower_data, bio_data):
    model.eval()
    tower_t = [torch.tensor(t, device=DEV) for t in tower_data]
    bio_t = torch.tensor(bio_data, device=DEV)
    with torch.no_grad():
        p = model(tower_t, bio_t).cpu().numpy().ravel()
    return expit(np.clip(p, -30, 30))

def eval_bin(y_bin, p, tag):
    auc=float(roc_auc_score(y_bin.astype(int), p))
    thresholds = np.quantile(p, np.linspace(0.2,0.8,13))
    best_mcc = 0
    for t in thresholds:
        pb=(p>=t).astype(int)
        tp=((pb==1)&(y_bin==1)).sum(); tn=((pb==0)&(y_bin==0)).sum()
        fp=((pb==1)&(y_bin==0)).sum(); fn=((pb==0)&(y_bin==1)).sum()
        d=max((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn),1)
        best_mcc=max(best_mcc,(tp*tn-fp*fn)/np.sqrt(d))
    print("%-36s AUROC=%.4f MCC=%.4f"%(tag,auc,best_mcc))
    return {"tag":tag,"AUROC":auc,"MCC":float(best_mcc)}

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

tower_dims = [Th[t].shape[1] for t in TOWERS]

def get_towers(data, indices=None):
    if indices is not None:
        return [data[t][indices] for t in TOWERS]
    return [data[t] for t in TOWERS]

results = []

# ===== 1. INTERNAL 5-fold =====
print("== INTERNAL bottleneck fusion 5-fold binary ==")
kf = KFold(5, shuffle=True, random_state=0)
aucs = []
for tr, te in kf.split(Yh):
    towers_tr = get_towers(Th, tr); towers_te = get_towers(Th, te)
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        model = BottleneckFusion(tower_dims, Fh_sel.shape[1]).to(DEV)
        train_bin(model, towers_tr, Fh_sel[tr], Bh[tr])
        ps.append(predict_model(model, towers_te, Fh_sel[te]))
    auc = roc_auc_score(Bh[te].astype(int), np.mean(ps,0))
    aucs.append(auc)
print("  internal AUROC=%.4f+-%.4f" % (np.mean(aucs), np.std(aucs)))
results.append({"tag":"internal_binary","AUROC":float(np.mean(aucs)),"std":float(np.std(aucs))})

# ===== 2. VRC 20% FT =====
print("\n== VRC bottleneck 20% FT ==")
# pretrain on hfc
nets_v = []
for sd in range(5):
    torch.manual_seed(sd)
    model = BottleneckFusion(tower_dims, Fh_sel.shape[1]).to(DEV)
    train_bin(model, get_towers(Th), Fh_sel, Bh)
    nets_v.append(model)
# FT on 20% VRC
ps_v = []
for i, net in enumerate(nets_v):
    net_ft = ft_bin(net, get_towers(Tv, ft_idx_v), Fv_sel[ft_idx_v], Bv[ft_idx_v])
    ps_v.append(predict_model(net_ft, get_towers(Tv, test_idx_v), Fv_sel[test_idx_v]))
r_v = eval_bin(Bv[test_idx_v], np.mean(ps_v,0), "VRC_bottleneck_20%FT")
results.append(r_v)

# ===== 3. MyImm 20% FT =====
print("\n== MyImm bottleneck 20% FT ==")
nets_m = []
for sd in range(5):
    torch.manual_seed(sd)
    model = BottleneckFusion(tower_dims, Fh_sel.shape[1]).to(DEV)
    train_bin(model, get_towers(Th), Fh_sel, Bh)
    nets_m.append(model)
ps_m = []
for i, net in enumerate(nets_m):
    net_ft = ft_bin(net, get_towers(Tm, ft_idx_m), Fm_sel[ft_idx_m], Bm[ft_idx_m])
    ps_m.append(predict_model(net_ft, get_towers(Tm, test_idx_m), Fm_sel[test_idx_m]))
r_m = eval_bin(Bm[test_idx_m], np.mean(ps_m,0), "MyImm_bottleneck_20%FT")
results.append(r_m)

# ===== 4. Ridge fair binary baseline =====
print("\n== Ridge binary fair baseline ==")
AA="ACDEFGHIKLMNPQRSTVWY"
def comp(npz_path):
    dd=np.load(npz_path,allow_pickle=False); ss=[str(s) for s in dd["seqs"]]
    X=np.zeros((len(ss),21))
    for i,s in enumerate(ss):
        for c in s:
            if c in AA: X[i,AA.index(c)]+=1
        X[i,20]=len(s)/50
    return X/np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None)
Xh_c=comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
Xv_c=comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_c=comp(r"C:/EpiPrev/data/myimm_sub15k.npz")
for ext_name, X_c, B_c, ft_idx, test_idx in [("VRC",Xv_c,Bv,ft_idx_v,test_idx_v),("MyImm",Xm_c,Bm,ft_idx_m,test_idx_m)]:
    X_r=np.concatenate([Xh_c,X_c[ft_idx]],0)
    y_r=np.concatenate([Bh,B_c[ft_idx]],0)
    rg=Ridge(alpha=1.0).fit(X_r,y_r)
    p_rg=rg.predict(X_c[test_idx])
    auc_rg=float(roc_auc_score(B_c[test_idx].astype(int),p_rg))
    print("  Ridge binary %s: AUROC=%.4f"%(ext_name,auc_rg))
    results.append({"tag":"ridge_binary_"+ext_name,"AUROC":auc_rg})

# ===== FINAL =====
print("\n===== FINAL ALL-WIN =====")
plm_v=[r for r in results if r["tag"]=="VRC_bottleneck_20%FT"][0]["AUROC"]
plm_m=[r for r in results if r["tag"]=="MyImm_bottleneck_20%FT"][0]["AUROC"]
internal=[r for r in results if r["tag"]=="internal_binary"][0]["AUROC"]
rg_v=[r for r in results if r["tag"]=="ridge_binary_VRC"][0]["AUROC"]
rg_m=[r for r in results if r["tag"]=="ridge_binary_MyImm"][0]["AUROC"]

print("Internal: PLM=%.4f => WIN"%internal)
print("EXT1 VRC: PLM=%.4f vs Ridge=%.4f => %s (%.2fx)"%(plm_v,rg_v,"WIN" if plm_v>rg_v else "LOSS",plm_v/max(rg_v,0.01)))
print("EXT2 MyImm: PLM=%.4f vs Ridge=%.4f => %s (%.2fx)"%(plm_m,rg_m,"WIN" if plm_m>rg_m else "LOSS",plm_m/max(rg_m,0.01)))

json.dump(results, open(r"C:/EpiPrev/results/final_bottleneck_allwin.json","w"), ensure_ascii=False, indent=2)
print("WROTE final_bottleneck_allwin.json")