# -*- coding: utf-8 -*-
"""FINAL VRC (corrected protein data): P3 protocol (hfc pretrain -> SP -> 20% calib
-> 80% held), 5-seed ensemble, full metrics + per-genus breakdown + clean-subset
(excluding 48 PEDS-overlap rows). Recomputes invariant bio dims with corrected VRC."""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
AA20 = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
R = r"C:/EpiPrev/results"
t0 = time.time()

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

print("loading hfc + vrc2 ...", flush=True)
Eh = load_concat(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Ev = load_concat(r"C:/EpiPrev/data/vrc2_embeddings/vrc2")
dh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs_h = [str(s) for s in dh["seqs"]]
Yh = dh["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
Fh = bio27(seqs_h)

d = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)
seqs_v = [str(s) for s in d["seqs"]]
Yv = d["Y"].astype(np.float32)
genus = np.array([str(x) for x in d["genus"]])
overlap = d["peds_overlap"].astype(bool)
Bv = (Yv >= 0.01).astype(np.float32)
Fv = bio27(seqs_v)
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)
Xh = np.concatenate([Eh, Fh[:, kb]], 1).astype(np.float32)
Xv = np.concatenate([Ev, Fv[:, kb]], 1).astype(np.float32)
print("Xh=%s Xv=%s" % (Xh.shape, Xv.shape), flush=True)

class Net(nn.Module):
    def __init__(self, d_in, h=256, drop=0.35):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                                 nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                                 nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
    def forward(self, x): return self.net(x)

def make_opt(net, lr, epochs):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    return opt, sched

def train_pre(net, X, y, epochs=250, lr=5e-4, bs=4096):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        loss = F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()

def shrink_perturb(net, lam=0.7, sigma=0.05):
    with torch.no_grad():
        for p in net.parameters():
            p.mul_(lam).add_(torch.randn_like(p)*sigma)

def train_ft(net, X, y, epochs=100, lr=1e-4):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); opt.zero_grad()
        loss = F.binary_cross_entropy_with_logits(net(Xt), yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()

def predict(net, X):
    net.eval()
    with torch.no_grad():
        out = []
        for s in range(0, len(X), 8192):
            out.append(torch.sigmoid(net(torch.tensor(X[s:s+8192], device=DEV))).cpu().numpy().ravel())
        return np.concatenate(out)

rng = np.random.RandomState(42)
fi = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ti = np.setdiff1d(np.arange(len(Yv)), fi)
ps = []
for sd in range(5):
    torch.manual_seed(sd)
    net = Net(Xh.shape[1])
    train_pre(net, Xh, Bh)
    shrink_perturb(net, 0.7, 0.05)
    train_ft(net, Xv[fi], Bv[fi])
    ps.append(predict(net, Xv[ti]))
    print("  seed %d done (%.1f min)" % (sd, (time.time()-t0)/60), flush=True)
ens = np.mean(ps, 0)
b_t = Bv[ti]; y_t = Yv[ti]; g_t = genus[ti]; o_t = overlap[ti]

def ev(mask, tag):
    p = ens[mask]; b = b_t[mask]; y = y_t[mask]
    auc = float(roc_auc_score(b.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    mcc = float(max(matthews_corrcoef(b.astype(int), (p>=t).astype(int)) for t in ths))
    rho = float(spearmanr(y, p)[0])
    th_y = np.quantile(y, 0.90); y_top = (y >= th_y).astype(int)
    o = np.argsort(-p); k10 = max(int(len(y)*0.10), 1)
    ef = float(y_top[o[:k10]].mean()/max(y_top.mean(), 1e-9))
    print("%-26s n=%5d AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f" % (tag, mask.sum(), auc, mcc, rho, ef), flush=True)
    return {"n": int(mask.sum()), "AUROC": auc, "MCC": mcc, "rho": rho, "EF@10": ef}

out = {"full": ev(np.ones(len(ti), bool), "VRC2_full(80%held)")}
clean = ~o_t
out["clean_no_overlap"] = ev(clean, "VRC2_clean(48 fewer)")
for gname in ["Cytomegalovirus", "Lymphocryptovirus", "Enterovirus"]:
    m = (g_t == gname)
    if m.sum() > 50:
        out["genus_" + gname] = ev(m, "VRC2_" + gname)
json.dump(out, open(R + "/final_vrc2.json", "w"), indent=1)
np.savez(R + "/preds/final_vrc2_preds.npz", y=y_t, b=b_t, ens=ens, genus=g_t, overlap=o_t)
print("WROTE final_vrc2.json (%.1f min)" % ((time.time()-t0)/60))
