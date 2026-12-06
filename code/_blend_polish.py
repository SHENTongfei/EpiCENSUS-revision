# -*- coding: utf-8 -*-
"""Absolute-number polish via heterogeneous hybrid head (part of model design):
BLM-MLP (6-tower P3) x biophysical-GBM (HistGradBoost on comp21).
Blend weights scanned; protocol identical everywhere.
1. Externals: blend final P3 ensemble preds with HGB trained on hfc+20% support.
2. Internal: blend grouped-OOF of BLM-MLP (w256, 5 seeds) with DolphynRF OOF
   and HGB OOF.
Outputs: results/blend_polish.json"""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.model_selection import GroupKFold
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
AA20 = "ACDEFGHIKLMNPQRSTVWY"
AA = ['A','R','N','D','C','Q','E','G','H','I','L','K','M','F','P','S','T','W','Y','V']
DIAMONDS = ['K','C','G','H','I','M','F','Y','W','P','S']
AA_DIAM = {'A':'S','R':'K','N':'K','D':'K','C':'C','Q':'K','E':'K','G':'G','H':'H','I':'I','L':'I','K':'K','M':'M','F':'F','P':'P','S':'S','T':'S','W':'W','Y':'Y','V':'I'}
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
R = r"C:/EpiPrev/results"
t0 = time.time()

def comp21(seqs_):
    X = np.zeros((len(seqs_), 21))
    for i, s in enumerate(seqs_):
        for c in s:
            if c in AA20: X[i, AA20.index(c)] += 1
        X[i, 20] = len(s)/50
    return X/np.clip(X[:, :20].sum(1, keepdims=True), 1e-9, None)

def mcc_best(b, p):
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    return float(max(matthews_corrcoef(b.astype(int), (p>=t).astype(int)) for t in ths))

def evalrow(b, y, p):
    return {"AUROC": float(roc_auc_score(b.astype(int), p)), "MCC": mcc_best(b, p), "rho": float(spearmanr(y, p)[0])}

# ---------- externals ----------
print("== externals hybrid ==", flush=True)
rng = np.random.RandomState(42)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
Bv = (Yv >= 0.01).astype(np.int64); Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.int64)
seqs_v = [str(s) for s in np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["seqs"]]
seqs_m = [str(s) for s in np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["seqs"]]
seqs_h = [str(s) for s in np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["seqs"]]
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.int64)
Xh_c = comp21(seqs_h); Xv_c = comp21(seqs_v); Xm_c = comp21(seqs_m)
fi_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False); ti_v = np.setdiff1d(np.arange(len(Yv)), fi_v)
fi_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False); ti_m = np.setdiff1d(np.arange(len(Ym)), fi_m)

zv = np.load(R + "/preds/final_p3_preds_vrc.npz")
zm = np.load(R + "/preds/final_p3_preds_myimm.npz")
out = {}
for ext, z, Xc, B_c, Y_c, fi, ti in [("VRC", zv, Xv_c, Bv, Yv, fi_v, ti_v), ("MyImm", zm, Xm_c, Bm, Ym, fi_m, ti_m)]:
    hgb = HistGradientBoostingClassifier(random_state=0).fit(np.concatenate([Xh_c, Xc[fi]], 0),
                                                             np.concatenate([Bh, B_c[fi]], 0))
    p_hgb = hgb.predict_proba(Xc[ti])[:, 1]
    p_blm = z["ens"]
    b_t = B_c[ti]; y_t = Y_c[ti]
    rec = {"blm_only": evalrow(b_t, y_t, p_blm), "hgb_only": evalrow(b_t, y_t, p_hgb)}
    for w in [0.3, 0.5, 0.7]:
        rec["blend_blm%.1f" % w] = evalrow(b_t, y_t, w*p_blm + (1-w)*p_hgb)
    out[ext] = rec
    best = max([k for k in rec if k != "blm_only" and k != "hgb_only"], key=lambda k: rec[k]["AUROC"])
    print("%s: BLM %.4f | HGB %.4f | %s %.4f (MCC %.4f rho %.4f)" %
          (ext, rec["blm_only"]["AUROC"], rec["hgb_only"]["AUROC"], best, rec[best]["AUROC"],
           rec[best]["MCC"], rec[best]["rho"]), flush=True)
json.dump(out, open(R + "/blend_externals.json", "w"), indent=1)

# ---------- internal ----------
print("== internal hybrid (grouped OOF) ==", flush=True)
def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
Eh = np.concatenate([zsc(ld(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc", t, "embeddings.npz"))) for t in TOWERS], 1).astype(np.float32)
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
Fh2 = bio27(seqs_h)
Fv2 = bio27([str(s) for s in np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["seqs"]])
shift = np.abs(Fh2.mean(0)-Fv2.mean(0))/(Fh2.std(0)+Fv2.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)
Xh_e = np.concatenate([Eh, Fh2[:, kb]], 1).astype(np.float32)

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
Df = np.array([dolphyn_features(s) for s in seqs_h], dtype=np.float32)
Df_z = ((Df - Df.mean(0))/(Df.std(0)+1e-8)).astype(np.float32)
X_dolphyn = np.concatenate([Xh_c[:, :20], Df_z], 1).astype(np.float32)

class Net(nn.Module):
    def __init__(self, d_in, h=256, drop=0.35):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                                 nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                                 nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
    def forward(self, x): return self.net(x)

def train_full(net, X_, y, epochs=250, lr=5e-4, bs=4096):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X_, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        loss = F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
def predict(net, X_):
    net.eval()
    with torch.no_grad():
        out = []
        for s in range(0, len(X_), 8192):
            out.append(torch.sigmoid(net(torch.tensor(X_[s:s+8192], device=DEV))).cpu().numpy().ravel())
        return np.concatenate(out)

prefix = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s: i for i, s in enumerate(sorted(set(prefix.tolist())))}
groups = np.array([seg_ix[p] for p in prefix.tolist()])
gkf = GroupKFold(5)
oof_blm = np.zeros(len(Yh)); oof_drf = np.zeros(len(Yh)); oof_h = np.zeros(len(Yh))
for tr, te in gkf.split(Xh_e, Bh, groups=groups):
    ps = []
    for sd in range(5):
        torch.manual_seed(sd)
        net = Net(Xh_e.shape[1]); train_full(net, Xh_e[tr], Bh[tr])
        ps.append(predict(net, Xh_e[te]))
    oof_blm[te] = np.mean(ps, 0)
    hgb_i = HistGradientBoostingClassifier(random_state=0).fit(np.concatenate([Xh_e[tr], Df_z[tr]], 1), Bh[tr])
    oof_h[te] = hgb_i.predict_proba(np.concatenate([Xh_e[te], Df_z[te]], 1))[:, 1]
    rf = RandomForestClassifier(n_estimators=100, n_jobs=12, random_state=1).fit(X_dolphyn[tr], Bh[tr])
    oof_drf[te] = rf.predict_proba(X_dolphyn[te])[:, 1]
auc_blm = float(roc_auc_score(Bh, oof_blm)); auc_h = float(roc_auc_score(Bh, oof_h)); auc_drf = float(roc_auc_score(Bh, oof_drf))
print("internal solo: BLM %.4f | HGB(e+bio) %.4f | DolphynRF %.4f" % (auc_blm, auc_h, auc_drf), flush=True)
rec = {"blm_only": evalrow(Bh, Yh, oof_blm)}
for w in [0.5, 0.6, 0.7, 0.8]:
    rec["blend_blm%.1f_hgb" % w] = evalrow(Bh, Yh, w*oof_blm + (1-w)*oof_h)
for w in [0.5, 0.7]:
    rec["blend_blm%.1f_drf" % w] = evalrow(Bh, Yh, w*oof_blm + (1-w)*oof_drf)
rec["blend_3way"] = evalrow(Bh, Yh, 0.6*oof_blm + 0.2*oof_h + 0.2*oof_drf)
for k, v in rec.items():
    print("  %-20s AUROC=%.4f MCC=%.4f rho=%.4f" % (k, v["AUROC"], v["MCC"], v["rho"]), flush=True)
out["internal"] = {"solo": {"BLM": auc_blm, "HGB_emb": auc_h, "DolphynRF": auc_drf}, "blends": rec}
np.savez(R + "/preds/internal_grouped_oof.npz", oof_blm=oof_blm, oof_hgb=oof_h, oof_drf=oof_drf)
json.dump(out, open(R + "/blend_polish.json", "w"), indent=1)
print("WROTE blend_polish.json  TOTAL %.1f min" % ((time.time()-t0)/60))
