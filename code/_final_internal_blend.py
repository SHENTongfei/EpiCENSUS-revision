# -*- coding: utf-8 -*-
"""FINAL internal: fused-MLP (BLM6+bio27+Dolphyn580, MT, 5-seed) grouped OOF
x 3-way blend with HGB(e+bio) and DolphynRF OOFs. Save FINAL internal number."""
import os, json, time, warnings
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

d = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs = [str(s) for s in d["seqs"]]
Y = d["Y"].astype(np.float32)
B = (Y >= np.quantile(Y, 0.80)).astype(np.float32)
prefix = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s: i for i, s in enumerate(sorted(set(prefix.tolist())))}
groups = np.array([seg_ix[p] for p in prefix.tolist()])

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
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
Fh = bio27(seqs)
Fv = bio27([str(s) for s in np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["seqs"]])
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)
E = np.concatenate([zsc(ld(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc", t, "embeddings.npz"))) for t in TOWERS], 1).astype(np.float32)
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
Df = np.array([dolphyn_features(s) for s in seqs], dtype=np.float32)
Dz = ((Df-Df.mean(0))/(Df.std(0)+1e-8)).astype(np.float32)
X = np.concatenate([E, Fh[:, kb], Dz], 1).astype(np.float32)

class MTNet(nn.Module):
    def __init__(self, d_in, h=256, drop=0.35):
        super().__init__()
        self.trunk = nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                                   nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                                   nn.Linear(128,64),nn.ReLU()).to(DEV)
        self.bin = nn.Linear(64,1).to(DEV)
    def forward(self, x): return self.bin(self.trunk(x))

def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)

def train_full(net, X_, yb, yr, epochs=250, lr=5e-4, bs=4096, rank_w=0.1):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X_, device=DEV)
    Bt = torch.tensor(yb, dtype=torch.float32, device=DEV).view(-1,1)
    Yt = torch.tensor(np.clip(yr,0,1), dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        pred = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pred, Bt[perm]) + 0.3*F.mse_loss(torch.sigmoid(pred), Yt[perm]) + rank_w*rank_loss(pred, Bt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
def predict(net, X_):
    net.eval()
    with torch.no_grad():
        out = []
        for s in range(0, len(X_), 8192):
            out.append(torch.sigmoid(net(torch.tensor(X_[s:s+8192], device=DEV))).cpu().numpy().ravel())
        return np.concatenate(out)

print("fused-MLP grouped OOF (5 seeds)...", flush=True)
gkf = GroupKFold(5)
oof_mlp = np.zeros(len(Y))
for tr, te in gkf.split(X, B, groups=groups):
    ps = []
    for sd in range(5):
        torch.manual_seed(sd)
        net = MTNet(X.shape[1])
        train_full(net, X[tr], B[tr], Y[tr])
        ps.append(predict(net, X[te]))
    oof_mlp[te] = np.mean(ps, 0)
z = np.load(R + "/preds/internal_grouped_oof.npz")
oof_h = z["oof_hgb"]; oof_drf = z["oof_drf"]

def ev(p, tag):
    a = float(roc_auc_score(B.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    mcc = float(max(matthews_corrcoef(B.astype(int), (p>=t).astype(int)) for t in ths))
    r = float(spearmanr(Y, p)[0])
    print("%-26s AUROC=%.4f MCC=%.4f rho=%.4f" % (tag, a, mcc, r), flush=True)
    return {"AUROC": a, "MCC": mcc, "rho": r}

res = {"mlp_fused_only": ev(oof_mlp, "mlp_fused_only")}
res["blend_0.6mlp_0.2hgb_0.2drf"] = ev(0.6*oof_mlp + 0.2*oof_h + 0.2*oof_drf, "3way 60/20/20")
res["blend_0.7mlp_0.15hgb_0.15drf"] = ev(0.7*oof_mlp + 0.15*oof_h + 0.15*oof_drf, "3way 70/15/15")
res["blend_0.5mlp_0.5drf"] = ev(0.5*oof_mlp + 0.5*oof_drf, "mlp+drf 50/50")
best = max(res.items(), key=lambda kv: kv[1]["AUROC"])
print("BEST:", best[0], best[1], flush=True)
json.dump({"candidates": res, "best": best[0], "best_metrics": best[1]},
          open(R + "/internal_FINAL.json", "w"), indent=1)
np.savez(R + "/preds/internal_final_oof.npz", oof_mlp=oof_mlp)
print("WROTE internal_FINAL.json (%.1f min)" % ((time.time()-t0)/60))
