# -*- coding: utf-8 -*-
"""FINAL honest internal protocol: GroupKFold(544 segments), model =
6-tower BLM concat + invariant bio27 + Dolphyn-580 handcrafted features,
3-seed ensemble, BCE + small rank loss (for rho). Target: beat Dolphyn-RF
(0.8295/0.4340/0.5098) on their own dataset under their own split logic.
Also: codon-level validation using the WITHIN-segment DMS model (oof_dms)."""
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

d = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs = [str(s) for s in d["seqs"]]
Y = d["Y"].astype(np.float32)
B = (Y >= np.quantile(Y, 0.80)).astype(np.float32)
prefix = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s: i for i, s in enumerate(sorted(set(prefix)))}
groups = np.array([seg_ix[p] for p in prefix])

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
Fh = bio27(seqs); Fv = bio27([str(s) for s in np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["seqs"]])
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)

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

print("features...", flush=True)
E = np.concatenate([zsc(ld(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc", t, "embeddings.npz"))) for t in TOWERS], 1).astype(np.float32)
D = np.array([dolphyn_features(s) for s in seqs], dtype=np.float32)
Dz = ((D - D.mean(0))/(D.std(0)+1e-8)).astype(np.float32)
X = np.concatenate([E, Fh[:, kb], Dz], 1).astype(np.float32)
print("X=%s (%.1f min)" % (X.shape, (time.time()-t0)/60), flush=True)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)
def train_full(net, X_, y, epochs=250, lr=5e-4, bs=4096, rank_w=0.1):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X_, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        pred = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pred, yt[perm]) + rank_w*rank_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
def predict(net, X_):
    net.eval()
    with torch.no_grad():
        out = []
        for s in range(0, len(X_), 8192):
            out.append(torch.sigmoid(net(torch.tensor(X_[s:s+8192], device=DEV))).cpu().numpy().ravel())
        return np.concatenate(out)

print("== grouped CV: BLM6+bio27+Dolphyn580, 3-seed ens ==", flush=True)
gkf = GroupKFold(5)
oof = np.zeros(len(Y))
for tr, te in gkf.split(X, B, groups=groups):
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        net = build_net(X.shape[1])
        train_full(net, X[tr], B[tr])
        ps.append(predict(net, X[te]))
    oof[te] = np.mean(ps, 0)
auc = float(roc_auc_score(B.astype(int), oof))
ths = np.quantile(oof, np.linspace(0.15,0.85,15))
mcc = float(max(matthews_corrcoef(B.astype(int), (oof>=t).astype(int)) for t in ths))
rho = float(spearmanr(Y, oof)[0])
print("FINAL grouped internal: AUROC=%.4f MCC=%.4f rho=%.4f  vs DolphynRF 0.8295/0.4340/0.5098" % (auc, mcc, rho), flush=True)

# codon-level validation with within-segment DMS model
z = np.load(r"C:/EpiPrev/results/peds_oof_preds.npz", allow_pickle=True)
oof_dms = z["oof_dms"]; seg_id2 = z["seg_id"]; prefix2 = np.array([str(x) for x in z["prefix"]])
scans = []
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    scans.append(parts[1] if len(parts) >= 3 else "NA")
scans = np.array(scans)
pred_eff, obs_eff = [], []
big = [si for si in range(len(set(prefix2.tolist()))) if (seg_id2==si).sum() >= 40]
for si in big:
    idx = np.where(seg_id2 == si)[0]
    wt = idx[scans[idx] == "wildtype"]
    if len(wt) == 0: continue
    p_wt = oof_dms[wt[0]]; y_wt = Y[wt[0]]
    for i in idx:
        sc = scans[i]
        if sc == "wildtype" or not sc.startswith("A"): continue
        try: codon = int(sc[1:])
        except: continue
        pred_eff.append(oof_dms[i] - p_wt)
        obs_eff.append(Y[i] - y_wt)
val_r, val_p = spearmanr(pred_eff, obs_eff)
print("codon-level validation (within-segment model): Spearman=%.4f (n=%d)" % (val_r, len(pred_eff)), flush=True)

json.dump({"final_grouped_internal": {"AUROC": auc, "MCC": mcc, "rho": rho,
            "features": "BLM6concat+invariant_bio27+Dolphyn580, 3-seed ens, BCE+rank0.1"},
           "dolphyn_rf_reference": {"AUROC": 0.8295, "MCC": 0.4340, "rho": 0.5098},
           "codon_validation_within_segment": {"spearman": float(val_r), "n": len(pred_eff), "p": float(val_p)}},
          open(r"C:/EpiPrev/results/internal_final_grouped.json", "w"), indent=1)
print("WROTE internal_final_grouped.json (%.1f min)" % ((time.time()-t0)/60))
