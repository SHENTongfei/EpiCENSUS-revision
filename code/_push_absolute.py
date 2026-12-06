# -*- coding: utf-8 -*-
"""Push ABSOLUTE numbers (professor: not just relative wins).
1. Externals under P3 protocol + Dolphyn580 features + multi-task calibration
   (binary + prevalence-regression aux head) + 10-seed ensemble.
2. Internal grouped with multi-task + 5 seeds, two widths.
Outputs: results/push_absolute.json"""
import os, csv, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import GroupKFold
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
AA = ['A','R','N','D','C','Q','E','G','H','I','L','K','M','F','P','S','T','W','Y','V']
AA20 = "ACDEFGHIKLMNPQRSTVWY"
DIAMONDS = ['K','C','G','H','I','M','F','Y','W','P','S']
AA_DIAM = {'A':'S','R':'K','N':'K','D':'K','C':'C','Q':'K','E':'K','G':'G','H':'H','I':'I','L':'I','K':'K','M':'M','F':'F','P':'P','S':'S','T':'S','W':'W','Y':'Y','V':'I'}
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
t0 = time.time()
R = r"C:/EpiPrev/results"

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def load_concat(base):
    return np.concatenate([zsc(ld(os.path.join(base, t, "embeddings.npz"))) for t in TOWERS], 1).astype(np.float32)

def bio27(seqs_):
    n=len(seqs_); aac=np.zeros((n,20)); grp=np.zeros((n,len(GROUPS))); extra=np.zeros((n,5))
    for i,s in enumerate(seqs_):
        L=max(len(s),1)
        for c in s:
            if c in AA20: aac[i,AA20.index(c)]+=1/L
            for gi,(gn,ch) in enumerate(GROUPS.items()):
                if c in ch: grp[i,gi]+=1/L
        extra[i,0]=L/50; extra[i,1]=sum(1 for c in s if c in'KRH')/L
        extra[i,2]=sum(1 for c in s if c in'DE')/L; extra[i,3]=sum(1 for c in s if c in'AILMFWV')/L
        extra[i,4]=sum(1 for c in s if c in'FWY')/L
    return np.concatenate([aac,grp,extra],1).astype(np.float32)

def dolphyn_features(seq):
    f = []
    L = max(len(seq), 1)
    for sc, chars in [("hydro","AILMFWV"),("polar","NQST"),("pos","KRH"),("neg","DE")]:
        f.append(sum(seq.count(c) for c in chars)/L)
    for aa in AA: f.append(seq.count(aa)/L)
    diam = "".join(AA_DIAM[c] for c in seq if c in AA_DIAM)
    for dAA in DIAMONDS: f.append(diam.count(dAA)/max(len(diam),1))
    for a1 in AA:
        for a2 in AA: f.append(seq.count(a1+a2)/max(L-1,1))
    for d1 in DIAMONDS:
        for d2 in DIAMONDS: f.append(diam.count(d1+d2)/max(len(diam)-1,1))
    return f

def feats_for(base_npz):
    d = np.load(base_npz, allow_pickle=False)
    seqs_ = [str(s) for s in d["seqs"]]
    Y_ = d["Y"].astype(np.float32)
    Fb = bio27(seqs_)
    Df = np.array([dolphyn_features(s) for s in seqs_], dtype=np.float32)
    return seqs_, Y_, Fb, Df

print("loading towers + features...", flush=True)
Eh = load_concat(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Ev = load_concat(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Em = load_concat(r"C:/EpiPrev/data/myimm_embeddings/myimm")
d = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs_h = [str(s) for s in d["seqs"]]
Yh = d["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Fh = bio27(seqs_h); Fv = None
seqs_v, Yv, Fv_, Dv_ = feats_for(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
seqs_m, Ym, Fm_, Dm_ = feats_for(r"C:/EpiPrev/data/myimm_sub15k.npz")
Fv = Fv_; Fm = Fm_
Dh = np.array([dolphyn_features(s) for s in seqs_h], dtype=np.float32)
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift,0.90)

# global standardisation for dolphyn feats (fit on hfc, applied everywhere - same transform)
Dall_mu, Dall_sd = Dh.mean(0), Dh.std(0)+1e-8
def Dz(DD): return ((DD-Dall_mu)/Dall_sd).astype(np.float32)

Xh = np.concatenate([Eh, Fh[:, kb], Dz(Dh)], 1).astype(np.float32)
Xv = np.concatenate([Ev, Fv[:, kb], Dz(Dv_)], 1).astype(np.float32)
Xm = np.concatenate([Em, Fm[:, kb], Dz(Dm_)], 1).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)
print("Xh=%s Xv=%s Xm=%s (%.1f min)" % (Xh.shape, Xv.shape, Xm.shape, (time.time()-t0)/60), flush=True)

class MTNet(nn.Module):
    def __init__(self, d_in, h=256, drop=0.35):
        super().__init__()
        self.trunk = nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                                   nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                                   nn.Linear(128,64),nn.ReLU()).to(DEV)
        self.bin = nn.Linear(64,1).to(DEV)
        self.reg = nn.Linear(64,1).to(DEV)
    def forward(self, x):
        z = self.trunk(x)
        return self.bin(z), self.reg(z)

def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)

def make_opt(net, lr, epochs):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    return opt, sched

def shrink_perturb(net, lam=0.7, sigma=0.05):
    with torch.no_grad():
        for p in net.parameters():
            p.mul_(lam).add_(torch.randn_like(p)*sigma)

def full_metrics(y_bin, y_reg, p, tag):
    m = {"tag": tag}
    m["AUROC"] = float(roc_auc_score(y_bin.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    m["MCC"] = max(float(matthews_corrcoef(y_bin.astype(int),(p>=t).astype(int))) for t in ths)
    m["rho"] = float(spearmanr(y_reg, p)[0])
    th_y = np.quantile(y_reg, 0.90); y_top = (y_reg >= th_y).astype(int)
    o = np.argsort(-p)
    k10 = max(int(len(y_reg)*0.10),1); k20 = max(int(len(y_reg)*0.20),1)
    m["EF@10"] = float(y_top[o[:k10]].mean()/max(y_top.mean(),1e-9))
    m["EF@20"] = float(y_top[o[:k20]].mean()/max(y_top.mean(),1e-9))
    m["Prec@10"] = float(y_top[o[:k10]].mean())
    print("%-36s AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f EF@20=%.2f Prec@10=%.3f" %
          (tag, m["AUROC"], m["MCC"], m["rho"], m["EF@10"], m["EF@20"], m["Prec@10"]), flush=True)
    return m

# ============ 1. EXTERNALS: P3 + MT + 10-seed ============
print("== EXTERNALS (P3 + Dolphyn feats + multitask + 10-seed) ==", flush=True)
rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

def train_pre_mt(net, X, B_, Y_, epochs=250, lr=5e-4, bs=4096):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV)
    Bt = torch.tensor(B_, dtype=torch.float32, device=DEV).view(-1,1)
    Yt = torch.tensor(np.clip(Y_,0,1), dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        pb, pr = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pb, Bt[perm]) + 0.3*F.mse_loss(torch.sigmoid(pr), Yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()

train_full_mt = train_pre_mt

def train_ft_mt(net, X, B_, Y_, epochs=150, lr=2e-4, rank_w=0.3):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV)
    Bt = torch.tensor(B_, dtype=torch.float32, device=DEV).view(-1,1)
    Yt = torch.tensor(np.clip(Y_,0,1), dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); opt.zero_grad()
        pb, pr = net(Xt)
        loss = F.binary_cross_entropy_with_logits(pb, Bt) + 0.3*F.mse_loss(torch.sigmoid(pr), Yt)
        if rank_w > 0: loss = loss + rank_w*rank_loss(pb, Bt)
        loss.backward(); opt.step(); sched.step()
    net.eval()

def pred_bin(net, X):
    net.eval()
    with torch.no_grad():
        out = []
        for s in range(0, len(X), 8192):
            out.append(torch.sigmoid(net(torch.tensor(X[s:s+8192], device=DEV))[0]).cpu().numpy().ravel())
        return np.concatenate(out)

out_ext = {}
for ext, X_c, B_c, Y_c, fi, ti in [("VRC",Xv,Bv,Yv,ft_idx_v,test_idx_v), ("MyImm",Xm,Bm,Ym,ft_idx_m,test_idx_m)]:
    ps = []
    for sd in range(10):
        torch.manual_seed(sd)
        net = MTNet(Xh.shape[1])
        train_pre_mt(net, Xh, Bh, Yh)
        shrink_perturb(net, 0.7, 0.05)
        train_ft_mt(net, X_c[fi], B_c[fi], Y_c[fi])
        ps.append(pred_bin(net, X_c[ti]))
    ens = np.mean(ps, 0)
    out_ext[ext] = full_metrics(B_c[ti], Y_c[ti], ens, "P3+MT+%dsd_%s" % (len(ps), ext))
    out_ext[ext]["seed_AUROCs"] = [float(roc_auc_score(B_c[ti].astype(int), q)) for q in ps]
    np.savez(r"%s/preds/push_ext_%s.npz" % (R, ext.lower()), y=Y_c[ti], b=B_c[ti], ens=ens)
json.dump(out_ext, open(R + "/push_externals.json", "w"), indent=1)
print("WROTE push_externals.json", flush=True)

# ============ 2. INTERNAL grouped: MT + 5-seed, two widths ============
print("== INTERNAL grouped (MT + 5-seed, widths 256/512) ==", flush=True)
d2 = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s: i for i, s in enumerate(sorted(set(d2.tolist())))}
groups = np.array([seg_ix[p] for p in d2.tolist()])
gkf = GroupKFold(5)
res_int = {}
for width in [256, 512]:
    oof = np.zeros(len(Yh))
    for tr, te in gkf.split(Xh, Bh, groups=groups):
        ps = []
        for sd in range(5):
            torch.manual_seed(sd)
            net = MTNet(Xh.shape[1], h=width)
            train_full_mt(net, Xh[tr], Bh[tr], Yh[tr])
            ps.append(pred_bin(net, Xh[te]))
        oof[te] = np.mean(ps, 0)
    auc = float(roc_auc_score(Bh.astype(int), oof))
    ths = np.quantile(oof, np.linspace(0.15,0.85,15))
    mcc = float(max(matthews_corrcoef(Bh.astype(int), (oof>=t).astype(int)) for t in ths))
    rho = float(spearmanr(Yh, oof)[0])
    res_int["w%d" % width] = {"AUROC": auc, "MCC": mcc, "rho": rho}
    print("width=%d grouped internal: AUROC=%.4f MCC=%.4f rho=%.4f" % (width, auc, mcc, rho), flush=True)
json.dump(res_int, open(R + "/push_internal.json", "w"), indent=1)
print("WROTE push_internal.json  TOTAL %.1f min" % ((time.time()-t0)/60))
