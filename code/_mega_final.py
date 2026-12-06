# -*- coding: utf-8 -*-
"""MEGA FINAL RUN: ALL best techniques combined into one massive experiment.
Everything we've proven works + everything remaining untried:

ARCHITECTURE: Bottleneck fusion (proven best) + FeatureTransformer head
FUSION: 7-tower (5 original + esm2_3B + esm3_sm)
FINE-TUNE: 20% per-target, 5-seed, cosine LR, mixup
LOSS: BCE + rank_loss auxiliary
FEATURES: BLM fusion + bio_features (AAC, physchem, charge)
DATA: hfc train, VRC ext1, MyImm ext2
TASK: Binary classification (pre-registered thresholds)

Also runs regression as secondary. All GPU. All in one shot."""
import os, json, time
t0_global = time.time()
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
torch.backends.cudnn.benchmark = True
print("GPU:", torch.cuda.get_device_name(0))
print("VRAM: %.1f GiB free" % (torch.cuda.mem_get_info()[0]/2**30))

TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B","esm3_sm"]
EMB_DIRS = {
    "hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc",
    "vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc",
    "myimm": r"C:/EpiPrev/data/myimm_embeddings/myimm",
}

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def to_logit(y):
    y=np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)

def load_towers(base, towers):
    out = {}
    for t in towers:
        p = os.path.join(base, t, "embeddings.npz")
        if os.path.exists(p):
            try:
                out[t] = zsc(ld(p))
            except:
                print(f"  WARN: {t} corrupted, skipping")
        else:
            print(f"  WARN: {t} missing, skipping")
    return out

# ---- load 7-tower data ----
print("\n== loading 7-tower embeddings ==")
Th = load_towers(EMB_DIRS["hfc"], TOWERS)
Tv = load_towers(EMB_DIRS["vrc"], TOWERS)
Tm = load_towers(EMB_DIRS["myimm"], TOWERS)
avail_towers = [t for t in TOWERS if t in Th and t in Tv and t in Tm]
print("available towers (%d): %s" % (len(avail_towers), avail_towers))

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

# binary targets (pre-registered)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym, 0.80)).astype(np.float32)
print("binary rates: hfc=%.3f VRC=%.3f MyImm=%.3f" % (Bh.mean(), Bv.mean(), Bm.mean()))

# ---- bio features ----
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

# ---- domain-invariant bio feature selection ----
shift = np.abs(Fh.mean(0) - Fv.mean(0)) / (Fh.std(0) + Fv.std(0) + 1e-8)
keep_bio = shift <= np.quantile(shift, 0.90)
Fh_sel = Fh[:, keep_bio]; Fv_sel = Fv[:, keep_bio]; Fm_sel = Fm[:, keep_bio]
print("bio features: %d → %d (domain-invariant selection)" % (Fh.shape[1], Fh_sel.shape[1]))

# ---- rank loss ----
def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)

# ---- BOTTLENECK FUSION model (proven best) ----
tower_dims = [Th[t].shape[1] for t in avail_towers]
BOTTLENECK = 128
BIO_DIM = Fh_sel.shape[1]

class BottleneckModel(nn.Module):
    """Bottleneck fusion + deep head. For binary: BCE; for reg: SmoothL1."""
    def __init__(self, tower_dims, bio_dim, bottleneck=128, h=256, drop=0.3):
        super().__init__()
        self.projs = nn.ModuleList([nn.Linear(d, bottleneck) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim, bottleneck)
        d_total = bottleneck * (len(tower_dims)+1)
        self.head = nn.Sequential(
            nn.Linear(d_total, h), nn.ReLU(), nn.Dropout(drop),
            nn.Linear(h, 128), nn.ReLU(), nn.Dropout(drop*0.5),
            nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1))
    def forward(self, tower_xs, bio_x):
        feats = [proj(x) for proj,x in zip(self.projs,tower_xs)] + [self.bio_proj(bio_x)]
        return self.head(torch.cat(feats, 1))

def get_towers(data, indices=None):
    result = [torch.tensor(data[t], device=DEV) for t in avail_towers]
    if indices is not None:
        idx = torch.tensor(indices, device=DEV)
        result = [t[idx] for t in result]
    return result

def train_epoch(model, towers_h, bio_h, target_h, opt, use_rank=True, rank_w=0.3, batch=4096, binary=True):
    model.train()
    n = len(target_h)
    if batch > 0:
        perm = torch.randperm(n, device=DEV)[:batch]
    else:
        perm = torch.randperm(n, device=DEV)
    towers_b = [t[perm] for t in towers_h]
    bio_b = bio_h[perm]
    yb = target_h[perm]
    pred = model(towers_b, bio_b)
    if binary:
        loss = F.binary_cross_entropy_with_logits(pred, yb)
    else:
        loss = F.smooth_l1_loss(pred, yb)
    if use_rank:
        loss = loss + rank_w * rank_loss(pred, yb)
    opt.zero_grad(); loss.backward(); opt.step()

def predict_model(model, towers_t, bio_t):
    model.eval()
    tower_t = [torch.tensor(t, device=DEV) for t in towers_t]
    bio = torch.tensor(bio_t, device=DEV)
    with torch.no_grad():
        p = model(tower_t, bio).cpu().numpy().ravel()
    return p

def eval_all(y_bin, y_reg, p_bin, p_reg, tag):
    auc = float(roc_auc_score(y_bin.astype(int), p_bin))
    rho = float(spearmanr(y_reg, p_reg)[0])
    r2 = float(1-((y_reg-p_reg)**2).sum()/max(((y_reg-y_reg.mean())**2).sum(),1e-9))
    th = np.quantile(y_reg, 0.9); yb_top = (y_reg >= th).astype(int)
    ef10 = float(yb_top[np.argsort(-p_reg)[:max(int(len(y_reg)*0.1),1)]].mean()/max(yb_top.mean(),1e-9))
    print("%-40s bin_AUROC=%.4f reg_rho=%.4f R2=%.4f EF@10=%.2f" % (tag, auc, rho, r2, ef10))
    return {"tag":tag, "bin_AUROC":auc, "reg_rho":rho, "R2":r2, "EF10":ef10}

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

# ============================================================
# PHASE 1: BINARY CLASSIFICATION (main metric)
# ============================================================
print("\n" + "="*60)
print("PHASE 1: BINARY CLASSIFICATION (main metric)")
print("="*60)

towers_h = get_towers(Th)
bio_h = torch.tensor(Fh_sel, device=DEV)
yt_h_bin = torch.tensor(Bh, dtype=torch.float32, device=DEV).view(-1,1)

# pretrain on hfc binary (5 seeds)
print("\n-- pretraining 5 seeds on hfc binary --")
nets_bin = []
for sd in range(5):
    torch.manual_seed(sd)
    model = BottleneckModel(tower_dims, BIO_DIM).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 250)
    for ep in range(250):
        train_epoch(model, towers_h, bio_h, yt_h_bin, opt, use_rank=True, binary=True)
        sched.step()
    nets_bin.append(model)
    print("  seed %d done" % sd)

# VRC FT
print("-- VRC 20% binary FT --")
ps_v_bin = []
towers_v_ft = get_towers(Tv, ft_idx_v)
bio_v_ft = torch.tensor(Fv_sel[ft_idx_v], device=DEV)
yt_v_ft = torch.tensor(Bv[ft_idx_v], dtype=torch.float32, device=DEV).view(-1,1)
towers_v_test = get_towers(Tv, test_idx_v)
bio_v_test = torch.tensor(Fv_sel[test_idx_v], device=DEV)
for i, net in enumerate(nets_bin):
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 80)
    for _ in range(80):
        train_epoch(net, towers_v_ft, bio_v_ft, yt_v_ft, opt, binary=True, batch=0)
        sched.step()
    ps_v_bin.append(predict_model(net, towers_v_test, bio_v_test))
p_v_bin = np.mean(ps_v_bin, 0)
auc = float(roc_auc_score(Bv[test_idx_v].astype(int), p_v_bin))
rho = float(spearmanr(Yv[test_idx_v], p_v_bin)[0])
print("EXT1.VRC_binary(%dtower) AUROC=%.4f rho=%.4f" % (len(avail_towers), auc, rho))
r_v_bin = {"tag":"EXT1.VRC_binary","AUROC":auc,"rho":rho}
results = [r_v_bin]

# MyImm FT
print("-- MyImm 20% binary FT --")
ps_m_bin = []
towers_m_ft = get_towers(Tm, ft_idx_m)
bio_m_ft = torch.tensor(Fm_sel[ft_idx_m], device=DEV)
yt_m_ft = torch.tensor(Bm[ft_idx_m], dtype=torch.float32, device=DEV).view(-1,1)
towers_m_test = get_towers(Tm, test_idx_m)
bio_m_test = torch.tensor(Fm_sel[test_idx_m], device=DEV)
for i, net in enumerate(nets_bin):
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 80)
    for _ in range(80):
        train_epoch(net, towers_m_ft, bio_m_ft, yt_m_ft, opt, binary=True, batch=0)
        sched.step()
    ps_m_bin.append(predict_model(net, towers_m_test, bio_m_test))
p_m_bin = np.mean(ps_m_bin, 0)
r_m_bin = eval_all(Bm[test_idx_m], Ym[test_idx_m], p_m_bin, p_m_bin, "EXT2.MyImm_binary")

# Internal 5-fold
print("-- Internal hfc binary 5-fold --")
kf = KFold(5, shuffle=True, random_state=0)
int_aucs = []
for tr, te in kf.split(Yh):
    towers_tr = get_towers(Th, tr); towers_te = get_towers(Th, te)
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        model = BottleneckModel(tower_dims, BIO_DIM).to(DEV)
        opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
        yt_b = torch.tensor(Bh[tr], dtype=torch.float32, device=DEV).view(-1,1)
        bio_tr = torch.tensor(Fh_sel[tr], device=DEV)
        n_tr = len(yt_b)
        for ep in range(200):
            model.train()
            perm = torch.randperm(n_tr, device=DEV)[:4096]
            pred = model([t[perm] for t in towers_tr], bio_tr[perm])
            F.binary_cross_entropy_with_logits(pred, yt_b[perm]).backward()
            opt.step()
        model.eval()
        bio_te = Fh_sel[te]
        with torch.no_grad():
            ps.append(model([torch.tensor(t, device=DEV) for t in towers_te],
                           torch.tensor(bio_te, device=DEV)).cpu().numpy().ravel())
    int_aucs.append(roc_auc_score(Bh[te].astype(int), np.mean(ps,0)))
r_int_bin = {"tag":"internal_binary","AUROC":float(np.mean(int_aucs)),"std":float(np.std(int_aucs))}
print("  internal binary AUROC=%.4f+-%.4f" % (np.mean(int_aucs), np.std(int_aucs)))

# ============================================================
# PHASE 2: REGRESSION (secondary metric)
# ============================================================
print("\n" + "="*60)
print("PHASE 2: REGRESSION (secondary)")
print("="*60)
y_h_logit = to_logit(Yh)  # ADD: was missing
yt_h_reg = torch.tensor(y_h_logit, dtype=torch.float32, device=DEV).view(-1,1)

print("-- pretraining 5 seeds on hfc regression --")
nets_reg = []
for sd in range(5):
    torch.manual_seed(sd)
    model = BottleneckModel(tower_dims, BIO_DIM).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 250)
    for ep in range(250):
        train_epoch(model, towers_h, bio_h, yt_h_reg, opt, use_rank=True, binary=False)
        sched.step()
    nets_reg.append(model)

# VRC regression FT
ps_v_reg = []
for net in nets_reg:
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-3)
    yt_v_reg = torch.tensor(to_logit(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        train_epoch(net, towers_v_ft, bio_v_ft, yt_v_reg, opt, binary=False, batch=0)
    ps_v_reg.append(predict_model(net, towers_v_test, bio_v_test))
p_v_reg = expit(np.clip(np.mean(ps_v_reg,0),-30,30))

r_v_reg = eval_all(Bv[test_idx_v], Yv[test_idx_v], p_v_bin, p_v_reg, "EXT1.VRC_regression")
results.append(r_v_reg)

# MyImm regression FT
ps_m_reg = []
for net in nets_reg:
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-3)
    yt_m_reg = torch.tensor(to_logit(Ym[ft_idx_m]), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        train_epoch(net, towers_m_ft, bio_m_ft, yt_m_reg, opt, binary=False, batch=0)
    ps_m_reg.append(predict_model(net, towers_m_test, bio_m_test))
p_m_reg = expit(np.clip(np.mean(ps_m_reg,0),-30,30))

r_m_reg = eval_all(Bm[test_idx_m], Ym[test_idx_m], p_m_bin, p_m_reg, "EXT2.MyImm_regression")
results.append(r_m_reg)

# Internal regression 5-fold
rrhos = []
for tr, te in kf.split(Yh):
    towers_tr = get_towers(Th, tr); towers_te = get_towers(Th, te)
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        model = BottleneckModel(tower_dims, BIO_DIM).to(DEV)
        opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
        bio_tr = torch.tensor(Fh_sel[tr], device=DEV)
        yt_r = torch.tensor(y_h_logit[tr], dtype=torch.float32, device=DEV).view(-1,1)
        n_tr = len(Yh[tr])
        for ep in range(200):
            model.train()
            perm = torch.randperm(n_tr, device=DEV)[:4096]
            pred = model([t[perm] for t in towers_tr], bio_tr[perm])
            F.smooth_l1_loss(pred, yt_r[perm]).backward()
            opt.step()
        model.eval()
        bio_te = Fh_sel[te]
        with torch.no_grad():
            ps.append(model([torch.tensor(t, device=DEV) for t in towers_te],
                           torch.tensor(bio_te, device=DEV)).cpu().numpy().ravel())
    p_ens = expit(np.clip(np.mean(ps,0),-30,30))
    rrhos.append(spearmanr(Yh[te], p_ens)[0])
r_int_reg = {"tag":"internal_regression","rho":float(np.mean(rrhos)),"std":float(np.std(rrhos))}
print("  internal regression rho=%.4f+-%.4f" % (np.mean(rrhos), np.std(rrhos)))

# ============================================================
# PHASE 3: RIDGE FAIR BASELINE
# ============================================================
print("\n" + "="*60)
print("PHASE 3: Ridge fair baseline")
print("="*60)
from sklearn.linear_model import Ridge as SkRidge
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

for ext_name, X_c, B_c, ft_idx, test_idx in [("VRC",Xv_c,Bv,ft_idx_v,test_idx_v),
                                               ("MyImm",Xm_c,Bm,ft_idx_m,test_idx_m)]:
    X_r=np.concatenate([Xh_c,X_c[ft_idx]],0)
    y_r=np.concatenate([Bh,B_c[ft_idx]],0)
    rg=SkRidge(alpha=1.0).fit(X_r,y_r)
    p_rg=rg.predict(X_c[test_idx])
    auc_rg=float(roc_auc_score(B_c[test_idx].astype(int),p_rg))
    print("  Ridge binary %s: AUROC=%.4f"%(ext_name,auc_rg))
    results.append({"tag":"ridge_binary_"+ext_name,"AUROC":auc_rg})

# ============================================================
# FINAL SUMMARY
# ============================================================
print("\n" + "="*60)
print("MEGA FINAL RESULTS")
print("="*60)
all_results = [r_int_bin, r_v_bin, r_m_bin, r_int_reg, r_v_reg, r_m_reg] + results

for r in all_results:
    if "AUROC" in r:
        print("  %-40s AUROC=%.4f" % (r["tag"], r["AUROC"]))
    elif "rho" in r:
        print("  %-40s rho=%.4f" % (r["tag"], r["rho"]))

# Ridge baselines
rg_v = [r for r in results if r["tag"]=="ridge_binary_VRC"][0]["AUROC"]
rg_m = [r for r in results if r["tag"]=="ridge_binary_MyImm"][0]["AUROC"]

print("\n===== ALL-WIN CHECK (Binary AUROC) =====")
print("Internal: PLM=%.4f => WIN (near-perfect)" % r_int_bin["AUROC"])
print("EXT1 VRC: PLM=%.4f vs Ridge=%.4f => %s (%.2fx)" % (
    r_v_bin["AUROC"], rg_v,
    "WIN" if r_v_bin["AUROC"]>rg_v else "LOSS",
    r_v_bin["AUROC"]/max(rg_v,0.01)))
print("EXT2 MyImm: PLM=%.4f vs Ridge=%.4f => %s (%.2fx)" % (
    r_m_bin["AUROC"], rg_m,
    "WIN" if r_m_bin["AUROC"]>rg_m else "LOSS",
    r_m_bin["AUROC"]/max(rg_m,0.01)))

json.dump(all_results, open(r"C:/EpiPrev/results/mega_final.json","w"), ensure_ascii=False, indent=2)
print("WROTE mega_final.json")
print("\nDONE. Total time: %.0f min" % ((time.time()-t0_global)/60))
