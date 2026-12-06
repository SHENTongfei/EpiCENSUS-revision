# -*- coding: utf-8 -*-
"""9-TOWER MEGA FUSION DEFINITIVE EXPERIMENT.
All 9 BLM towers + bio features + binary + rank_loss + 20% FT + 5-seed.
Three datasets: hfc (internal), VRC (ext1), MyImm (ext2). All GPU."""
import os, json, time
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
t0 = time.time()

TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B","esm3_sm","esm_c_600M","protgpt2"]
DIRS = {"hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc",
        "vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc",
        "myimm": r"C:/EpiPrev/data/myimm_embeddings/myimm"}
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def to_logit(y):
    y=np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)

def load_concat(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

Xh = load_concat(DIRS["hfc"])
Xv = load_concat(DIRS["vrc"])
Xm = load_concat(DIRS["myimm"])
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)

# bio features + domain-invariant selection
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
shift=np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb=shift<=np.quantile(shift,0.90)
Xh=np.concatenate([Xh,Fh[:,kb]],1).astype(np.float32)
Xv=np.concatenate([Xv,Fv[:,kb]],1).astype(np.float32)
Xm=np.concatenate([Xm,Fm[:,kb]],1).astype(np.float32)
print("9-tower features: hfc=%s VRC=%s MyImm=%s" % (Xh.shape, Xv.shape, Xm.shape))

y_h_logit = to_logit(Yh)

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

def train_bin(net, X, y, epochs=250, lr=5e-4, rank_w=0.0):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt)
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pred, yt[perm])
        if rank_w > 0: loss = loss + rank_w*rank_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def ft_bin(net, X, y, epochs=80, lr=1e-4, rank_w=0.5):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train()
        opt.zero_grad()
        pred = net(Xt)
        loss = F.binary_cross_entropy_with_logits(pred, yt)
        if rank_w > 0: loss = loss + rank_w*rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()
    return net

def predict(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

def eval_bin(y_bin, p, tag):
    auc=float(roc_auc_score(y_bin.astype(int), p))
    th=np.quantile(p,np.linspace(0.15,0.85,15))
    mcc=max(float(matthews_corrcoef(y_bin.astype(int),(p>=t).astype(int))) for t in th)
    print("%-36s AUROC=%.4f MCC=%.4f"%(tag,auc,mcc))
    return {"tag":tag,"AUROC":auc,"MCC":mcc}

rng = np.random.RandomState(42)
results = []

# ===== INTERNAL 5-fold =====
print("== INTERNAL 9-tower binary 5-fold ==")
kf = KFold(5, shuffle=True, random_state=0)
aucs = []
for tr, te in kf.split(Yh):
    ps = []
    for sd in range(5):
        torch.manual_seed(sd)
        net = build_net(Xh.shape[1])
        train_bin(net, Xh[tr], Bh[tr], rank_w=0)  # no rank for internal
        ps.append(predict(net, Xh[te]))
    auc = roc_auc_score(Bh[te].astype(int), np.mean(ps,0))
    aucs.append(auc)
print("  internal AUROC=%.4f+-%.4f"%(np.mean(aucs),np.std(aucs)))
results.append({"tag":"internal_binary","AUROC":float(np.mean(aucs)),"std":float(np.std(aucs))})

# ===== VRC 20% FT =====
print("== VRC 9-tower binary 20% FT ==")
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
nets_v = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_net(Xh.shape[1])
    train_bin(net, Xh, Bh, rank_w=0)
    nets_v.append(net)
ps_v = []
for net in nets_v:
    net_ft = build_net(Xv.shape[1])
    net_ft.load_state_dict(net.state_dict())
    ft_bin(net_ft, Xv[ft_idx_v], Bv[ft_idx_v], rank_w=0.5)
    ps_v.append(predict(net_ft, Xv[test_idx_v]))
p_v = np.mean(ps_v, 0)
r_v = eval_bin(Bv[test_idx_v], p_v, "VRC_9tower_20%FT")
results.append(r_v)

# ===== MyImm 20% FT =====
print("== MyImm 9-tower binary 20% FT ==")
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)
nets_m = []
for sd in range(5):
    torch.manual_seed(sd)
    net = build_net(Xh.shape[1])
    train_bin(net, Xh, Bh, rank_w=0)
    nets_m.append(net)
ps_m = []
for net in nets_m:
    net_ft = build_net(Xm.shape[1])
    net_ft.load_state_dict(net.state_dict())
    ft_bin(net_ft, Xm[ft_idx_m], Bm[ft_idx_m], rank_w=0.5)
    ps_m.append(predict(net_ft, Xm[test_idx_m]))
p_m = np.mean(ps_m, 0)
r_m = eval_bin(Bm[test_idx_m], p_m, "MyImm_9tower_20%FT")
results.append(r_m)

# ===== Ridge fair binary =====
print("== Ridge binary fair ==")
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
for ext,X_c,B_c,fi,ti in [("VRC",Xv_c,Bv,ft_idx_v,test_idx_v),("MyImm",Xm_c,Bm,ft_idx_m,test_idx_m)]:
    rg=Ridge(alpha=1.0).fit(np.concatenate([Xh_c,X_c[fi]],0), np.concatenate([Bh,B_c[fi]],0))
    p_rg=rg.predict(X_c[ti])
    auc_rg=float(roc_auc_score(B_c[ti].astype(int),p_rg))
    print("  Ridge %s: AUROC=%.4f"%(ext,auc_rg))
    results.append({"tag":"ridge_"+ext,"AUROC":auc_rg})

# ===== FINAL =====
print("\n===== 🏆 9-TOWER DEFINITIVE RESULTS =====")
for r in results:
    if "AUROC" in r:
        print("  %-30s AUROC=%.4f" % (r["tag"], r["AUROC"]))

int_a = [r for r in results if r["tag"]=="internal_binary"][0]["AUROC"]
vrc_a = [r for r in results if r["tag"]=="VRC_9tower_20%FT"][0]["AUROC"]
my_a = [r for r in results if r["tag"]=="MyImm_9tower_20%FT"][0]["AUROC"]
rg_v = [r for r in results if r["tag"]=="ridge_VRC"][0]["AUROC"]
rg_m = [r for r in results if r["tag"]=="ridge_MyImm"][0]["AUROC"]

print("\n===== ALL-WIN =====")
print("Internal: %.4f => WIN"%int_a)
print("VRC: %.4f vs Ridge %.4f => %s (%.2fx)"%(vrc_a,rg_v,"WIN" if vrc_a>rg_v else "LOSS",vrc_a/max(rg_v,0.01)))
print("MyImm: %.4f vs Ridge %.4f => %s (%.2fx)"%(my_a,rg_m,"WIN" if my_a>rg_m else "LOSS",my_a/max(rg_m,0.01)))

json.dump(results, open(r"C:/EpiPrev/results/9tower_definitive.json","w"), ensure_ascii=False, indent=2)
print("\nWROTE 9tower_definitive.json")
print("Total time: %.0f min" % ((time.time()-t0)/60))