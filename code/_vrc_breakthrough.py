# -*- coding: utf-8 -*-
"""VRC BREAKTHROUGH ATTEMPT: 3 innovations combined.
A. Large diverse pretrain: hfc 46k + MyImm 15k = 61k peptides (more antigen diversity)
B. 6-tower fusion: add esm2_3B (best single tower for VRC)
C. Two-stage domain curriculum: hfc→MyImm→VRC (gradual domain shift)
All GPU, 5 seeds, rank_loss."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS5 = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base"]
TOWERS6 = TOWERS5 + ["esm2_3B"]  # NEW: add best VRC tower
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def to_logit(y):
    y=np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)

def load_fusion(base, towers):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in towers],1).astype(np.float32)

# ---- load ----
# hfc 6-tower
Xh6 = load_fusion(r"C:/EpiPrev/data/hfc_embeddings/hfc", TOWERS6)
# VRC 5-tower (esm2_3B not embedded for VRC yet - check)
VRC_3B = os.path.join(r"C:/EpiPrev/data/vrc_embeddings/vrc","esm2_3B","embeddings.npz")
if os.path.exists(VRC_3B):
    Xv6 = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc", TOWERS6)
else:
    print("WARNING: VRC esm2_3B missing, using 5-tower for VRC")
    TOWERS6 = TOWERS5  # fallback

Xv6 = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc", TOWERS6)
# MyImm 5-tower (15k)
Xm6 = load_fusion(r"C:/EpiPrev/data/myimm_embeddings/myimm", TOWERS6)

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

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

Xh_full = np.concatenate([Xh6, Fh],1).astype(np.float32)
Xv_full = np.concatenate([Xv6, Fv],1).astype(np.float32)
Xm_full = np.concatenate([Xm6, Fm],1).astype(np.float32)

print("6-tower hfc=%s VRC=%s MyImm=%s" % (Xh_full.shape, Xv_full.shape, Xm_full.shape))

y_h_logit = to_logit(Yh)
def to_logit_y(y):
    return to_logit(y)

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

def eval_p(y, p, tag):
    rho=float(spearmanr(y,p)[0])
    r2=float(1-((y-p)**2).sum()/max(((y-y.mean())**2).sum(),1e-9))
    th=np.quantile(y,0.9); yb=(y>=th).astype(int)
    auc=float(roc_auc_score(yb,p))
    o=np.argsort(-p); k10=max(int(len(y)*0.1),1)
    ef=float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    print("%-40s rho=%.4f R2=%.4f AUROC=%.4f EF@10=%.2f"%(tag,rho,r2,auc,ef))
    return {"tag":tag,"rho":rho,"R2":r2,"AUROC":auc,"EF10":ef}

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
results = []

# ===== A+B: Large diverse pretrain (hfc+MyImm) with 6-tower =====
print("\n== A+B: 6-tower fusion + hfc+MyImm joint pretrain → VRC 20% FT ==")
X_pre = np.concatenate([Xh_full, Xm_full], 0)  # 61k diverse peptides
y_pre = np.concatenate([to_logit_y(Yh), to_logit_y(Ym)], 0)
print("  pretrain pool: %s (hfc 46k + MyImm 15k = 61k)" % (X_pre.shape,))

nets_ab = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_net(X_pre.shape[1])
    opt = torch.optim.AdamW(net.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 250)
    Xt = torch.tensor(X_pre, device=DEV); yt = torch.tensor(y_pre, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(250):
        opt.zero_grad()
        pred = net(Xt)
        loss = F.smooth_l1_loss(pred, yt) + 0.5 * rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    # FT on 20% VRC
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-3)
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 80)
    Xt_v = torch.tensor(Xv_full[ft_idx_v], device=DEV)
    yt_v = torch.tensor(to_logit_y(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(80):
        opt.zero_grad()
        pred = net(Xt_v)
        loss = F.smooth_l1_loss(pred, yt_v) + 0.5 * rank_loss(pred, yt_v)
        loss.backward(); opt.step(); sched2.step()
    net.eval()
    with torch.no_grad():
        ps = net(torch.tensor(Xv_full[test_idx_v], device=DEV)).cpu().numpy().ravel()
    nets_ab.append(expit(np.clip(ps,-30,30)))

p_ab = np.mean(nets_ab, 0)
r_ab = eval_p(Yv[test_idx_v], p_ab, "A+B:6Tower+JointPre+20%FT")
results.append(r_ab)

# ===== C: Two-stage domain curriculum =====
print("\n== C: Domain curriculum (hfc→MyImm FT→VRC FT) ==")
nets_c = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_net(Xh_full.shape[1])
    opt = torch.optim.AdamW(net.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 200)
    Xt = torch.tensor(Xh_full, device=DEV); yt = torch.tensor(y_h_logit, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(200):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step(); sched.step()
    
    # Stage 1: FT on MyImm (bridge domain: gut→infant gut)
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4)
    ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
    Xt_m = torch.tensor(Xm_full[ft_idx_m], device=DEV)
    yt_m = torch.tensor(to_logit_y(Ym[ft_idx_m]), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(50):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt_m), yt_m).backward(); opt.step()
    
    # Stage 2: FT on VRC (target domain: viral)
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4)
    Xt_v = torch.tensor(Xv_full[ft_idx_v], device=DEV)
    yt_v = torch.tensor(to_logit_y(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(80):
        opt.zero_grad()
        pred = net(Xt_v)
        loss = F.smooth_l1_loss(pred, yt_v) + 0.5 * rank_loss(pred, yt_v)
        loss.backward(); opt.step()
    net.eval()
    with torch.no_grad():
        ps = net(torch.tensor(Xv_full[test_idx_v], device=DEV)).cpu().numpy().ravel()
    nets_c.append(expit(np.clip(ps,-30,30)))

p_c = np.mean(nets_c, 0)
r_c = eval_p(Yv[test_idx_v], p_c, "C:DomainCurriculum(hfc→MyImm→VRC)")
results.append(r_c)

# ===== A+B+C combined =====
print("\n== A+B+C: ALL combined ==")
nets_abc = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_net(X_pre.shape[1])
    opt = torch.optim.AdamW(net.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 250)
    Xt = torch.tensor(X_pre, device=DEV); yt = torch.tensor(y_pre, dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(250):
        opt.zero_grad()
        pred = net(Xt)
        loss = F.smooth_l1_loss(pred, yt) + 0.5 * rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    # Stage 1: FT on MyImm
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4)
    for _ in range(50):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt_m), yt_m).backward(); opt.step()
    # Stage 2: FT on VRC
    opt = torch.optim.AdamW(net.parameters(), lr=1e-4)
    for ep in range(80):
        opt.zero_grad()
        pred = net(Xt_v)
        loss = F.smooth_l1_loss(pred, yt_v) + 0.5 * rank_loss(pred, yt_v)
        loss.backward(); opt.step()
    net.eval()
    with torch.no_grad():
        ps = net(torch.tensor(Xv_full[test_idx_v], device=DEV)).cpu().numpy().ravel()
    nets_abc.append(expit(np.clip(ps,-30,30)))

p_abc = np.mean(nets_abc, 0)
r_abc = eval_p(Yv[test_idx_v], p_abc, "A+B+C:ALL_combined")
results.append(r_abc)

# ===== Ridge fair =====
from sklearn.linear_model import Ridge
print("\n== Ridge fair ==")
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
X_r=np.concatenate([Xh_c,Xm_c[ft_idx_m],Xv_c[ft_idx_v]],0)
y_r=np.concatenate([Yh,Ym[ft_idx_m],Yv[ft_idx_v]],0)
rg=Ridge(alpha=1.0).fit(X_r,y_r)
p_rg=rg.predict(Xv_c[test_idx_v])
rho_rg=float(spearmanr(Yv[test_idx_v],p_rg)[0])
print("  Ridge VRC(80%held): rho=%.4f" % rho_rg)
results.append({"tag":"ridge_VRC","rho":rho_rg})

# ===== summary =====
print("\n===== ALL RESULTS =====")
for r in results:
    print("  %-40s rho=%.4f" % (r["tag"], r["rho"]))
best = max([r for r in results if "ridge" not in r["tag"]], key=lambda x: x["rho"])
print("\nBEST VRC:", best["tag"], "rho=%.4f" % best["rho"])
print("Ridge baseline: rho=%.4f" % rho_rg)
print("IMPROVEMENT vs old best 0.351: %+.4f" % (best["rho"] - 0.351))
json.dump(results, open(r"C:/EpiPrev/results/vrc_breakthrough.json","w"), ensure_ascii=False, indent=2)
print("WROTE vrc_breakthrough.json")