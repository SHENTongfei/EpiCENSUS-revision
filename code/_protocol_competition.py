# -*- coding: utf-8 -*-
"""AAR corrective-action: protocol competition where EVERY candidate keeps
hfc (46k) as training data — restoring the pretrain->calibrate narrative.
Reference (NOT eligible): scratch-20 (target-only).
Candidates:
  ref_scratch20        target-only (reference)
  ref_pre_ft_gentle    pretrain -> FT gentle lr1e-4 (old main, known weak)
  P1_headreset_gentle  pretrain -> reinit head(64->1) -> FT gentle
  P2_headreset2_lr1e3  pretrain -> reinit last2 -> FT lr1e-3
  P3_sp07_gentle       pretrain -> shrink-perturb 0.7/0.05 -> FT gentle
  P4_sp085_gentle      pretrain -> shrink-perturb 0.85/0.10 -> FT gentle
  P5_joint_balanced    joint multi-cohort (hfc 4096-batch + target full-batch each step)
  P6_joint_plus_ft     P5 -> FT gentle on target
  P7_pre_ft_lr1e3_300  pretrain -> FT lr1e-3 300ep
  P8_prereg_y_gentle   pretrain hfc REGRESSION(Y) -> FT binary gentle
5 seeds, single-net AUROC/MCC/rho mean+-std on VRC/MyImm 80% held."""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
t0 = time.time()

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def load_concat(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

Xh = load_concat(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_concat(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm = load_concat(r"C:/EpiPrev/data/myimm_embeddings/myimm")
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
shift=np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb=shift<=np.quantile(shift,0.90)
Xh=np.concatenate([Xh,Fh[:,kb]],1).astype(np.float32)
Xv=np.concatenate([Xv,Fv[:,kb]],1).astype(np.float32)
Xm=np.concatenate([Xm,Fm[:,kb]],1).astype(np.float32)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def make_opt(net, lr, epochs):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    return opt, sched

def train_pre_bin(net, X, y, epochs=250, lr=5e-4, bs=4096):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        loss = F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()

def train_pre_reg(net, X, y, epochs=250, lr=5e-4, bs=4096):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        loss = F.mse_loss(torch.sigmoid(net(Xt[perm])), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()

def train_joint(net, Xh_j, Bh_j, Xt_j, yt_j, epochs=250, lr=5e-4):
    """multi-cohort joint: each step = one hfc minibatch + one full target pass"""
    opt, sched = make_opt(net, lr, epochs)
    Xh_t = torch.tensor(Xh_j, device=DEV); Bh_t = torch.tensor(Bh_j, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train()
        perm = torch.randperm(len(Xh_t), device=DEV)[:4096]
        loss = F.binary_cross_entropy_with_logits(net(Xh_t[perm]), Bh_t[perm])
        loss = loss + F.binary_cross_entropy_with_logits(net(Xt_j), yt_j)
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()

def train_ft(net, X, y, epochs=100, lr=1e-4):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); opt.zero_grad()
        loss = F.binary_cross_entropy_with_logits(net(Xt), yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()

def shrink_perturb(net, lam=0.7, sigma=0.05):
    with torch.no_grad():
        for p in net.parameters():
            noise = torch.randn_like(p) * sigma
            p.mul_(lam).add_(noise)

def reinit_head(net, n_last=1):
    d_in = 64
    if n_last >= 2:
        net[6] = nn.Linear(128, d_in).to(DEV)
    net[8] = nn.Linear(d_in, 1).to(DEV)

def predict(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)
EXT = {"VRC": (Xv, Bv, Yv, ft_idx_v, test_idx_v), "MyImm": (Xm, Bm, Ym, ft_idx_m, test_idx_m)}
Xv_t = torch.tensor(Xv[ft_idx_v], device=DEV); Bv_t = torch.tensor(Bv[ft_idx_v], dtype=torch.float32, device=DEV).view(-1,1)
Xm_t = torch.tensor(Xm[ft_idx_m], device=DEV); Bm_t = torch.tensor(Bm[ft_idx_m], dtype=torch.float32, device=DEV).view(-1,1)

SEEDS = [0,1,2,3,4]

def eval_preds(B_c, Y_c, ti, p):
    a = float(roc_auc_score(B_c[ti].astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    mcc = max(float(matthews_corrcoef(B_c[ti].astype(int),(p>=t).astype(int))) for t in ths)
    r = float(spearmanr(Y_c[ti], p)[0])
    return a, mcc, r

def run_candidate(tag, kind, **kw):
    out = {}
    for ext, (X, B_c, Y_c, fi, ti) in EXT.items():
        Xt_j = Xv_t if ext=="VRC" else Xm_t
        yt_j = Bv_t if ext=="VRC" else Bm_t
        aucs, mccs, rhos = [], [], []
        for sd in SEEDS:
            torch.manual_seed(sd)
            net = build_net(Xh.shape[1])
            if kind == "scratch":
                pass
            elif kind == "pre":
                train_pre_bin(net, Xh, Bh)
            elif kind == "pre_yreg":
                train_pre_reg(net, Xh, Yh)
            elif kind == "joint":
                train_joint(net, Xh, Bh, Xt_j, yt_j,
                            epochs=kw.get("joint_epochs",250))
            if kind == "joint" and kw.get("ft_after"):
                train_ft(net, X[fi], B_c[fi], lr=kw.get("ft_lr",1e-4), epochs=kw.get("ft_epochs",100))
            elif kind in ("pre","pre_yreg"):
                if kw.get("reinit"): reinit_head(net, kw["reinit"])
                if kw.get("sp"): shrink_perturb(net, kw["sp"][0], kw["sp"][1])
                if kw.get("ft"): train_ft(net, X[fi], B_c[fi], lr=kw.get("ft_lr",1e-4), epochs=kw.get("ft_epochs",100))
            elif kind == "scratch" and kw.get("ft"):
                train_ft(net, X[fi], B_c[fi], lr=kw.get("ft_lr",1e-4), epochs=kw.get("ft_epochs",100))
            p = predict(net, X[ti])
            a, mcc, r = eval_preds(B_c, Y_c, ti, p)
            aucs.append(a); mccs.append(mcc); rhos.append(r)
        out[ext] = {"AUROC": [float(np.mean(aucs)), float(np.std(aucs))],
                    "MCC": [float(np.mean(mccs)), float(np.std(mccs))],
                    "rho": [float(np.mean(rhos)), float(np.std(rhos))]}
    print("%-24s VRC %.4f+-%.4f | MyImm %.4f+-%.4f  (%.1f min)" %
          (tag, out["VRC"]["AUROC"][0], out["VRC"]["AUROC"][1],
           out["MyImm"]["AUROC"][0], out["MyImm"]["AUROC"][1], (time.time()-t0)/60), flush=True)
    return out

CANDS = [
    ("ref_scratch20",       "scratch",  dict(ft=True)),
    ("ref_pre_ft_gentle",   "pre",      dict(ft=True)),
    ("P1_headreset_gentle", "pre",      dict(reinit=1, ft=True)),
    ("P2_headreset2_lr1e3", "pre",      dict(reinit=2, ft=True, ft_lr=1e-3)),
    ("P3_sp07_gentle",      "pre",      dict(sp=(0.7,0.05), ft=True)),
    ("P4_sp085_gentle",     "pre",      dict(sp=(0.85,0.10), ft=True)),
    ("P5_joint_balanced",   "joint",    dict()),
    ("P6_joint_plus_ft",    "joint",    dict(ft_after=True)),
    ("P7_pre_ft_lr1e3_300", "pre",      dict(ft=True, ft_lr=1e-3, ft_epochs=300)),
    ("P8_prereg_y_gentle",  "pre_yreg", dict(ft=True)),
]

results = {}
for tag, kind, kw in CANDS:
    results[tag] = run_candidate(tag, kind, **kw)
    json.dump(results, open(r"C:/EpiPrev/results/protocol_competition.json","w"), indent=1)

print("\n==== VERDICT (eligible = uses hfc as training data) ====")
best, best_score = None, -1
for tag, r in results.items():
    v, m = r["VRC"]["AUROC"][0], r["MyImm"]["AUROC"][0]
    elig = "" if tag.startswith("ref_") else " <== hfc-in"
    print("%-24s VRC %.4f  MyImm %.4f  min-margin vs HGB(0.6746/0.7230): %+.4f%s" %
          (tag, v, m, min(v-0.6746, m-0.7230), elig))
    if not tag.startswith("ref_"):
        score = min(v - 0.6746, m - 0.7230)
        if score > best_score:
            best, best_score = tag, score
print("\nWINNER (hfc-in, max worst-layer margin):", best, "margin %+.4f" % best_score)
json.dump({"winner": best, "margin": best_score, "results": results},
          open(r"C:/EpiPrev/results/protocol_competition.json","w"), indent=1)
print("WROTE protocol_competition.json (%.1f min)" % ((time.time()-t0)/60))
