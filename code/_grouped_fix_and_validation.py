# -*- coding: utf-8 -*-
"""CRITICAL FIX + DEEP BIOLOGY (PEDS = Public Epitope Dataset, 544 phage-protein
segments x sliding alanine scans; row-split CV had near-duplicate leakage).

1. Rebuild segment ids (prefix, row order = CSV order).
2. HONEST internal: GroupKFold(5) on segments -> grouped OOF AUROC (6-tower P3-style)
   + classical baselines (RF/HGB/Ridge) under the SAME grouped splits.
3. Model-vs-experiment validation:
   a. per-segment Spearman(P_model, Y_observed) across alanine variants (grouped OOF preds)
   b. codon-level: observed scan effect (Y_variant - Y_wt) vs model effect (P_variant - P_wt)
4. Within-segment DMS protocol: per-segment KFold(5) -> landscape predictability.
Outputs: results/internal_grouped_fix.json, results/peds_validation.json"""
import os, csv, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import GroupKFold, KFold
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import Ridge
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
OUT = r"C:/EpiPrev/results"
t0 = time.time()

# ---------- data + segment ids ----------
d = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs = [str(s) for s in d["seqs"]]
Y = d["Y"].astype(np.float32)
B = (Y >= np.quantile(Y, 0.80)).astype(np.float32)

prefix = []
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    prefix.append(row[0].split("_")[0])
prefix = np.array(prefix)
assert len(prefix) == len(seqs), (len(prefix), len(seqs))
segs = sorted(set(prefix))
seg_ix = {s: i for i, s in enumerate(segs)}
seg_id = np.array([seg_ix[p] for p in prefix])
print("rows=%d segments=%d variants/seg mean=%.1f" % (len(seqs), len(segs), len(seqs)/len(segs)), flush=True)
np.save(r"C:/EpiPrev/data/hfc_segments.npy", prefix)

AA = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
def bio_feat(seqs_):
    n=len(seqs_); aac=np.zeros((n,20)); grp=np.zeros((n,len(GROUPS))); extra=np.zeros((n,5))
    for i,s in enumerate(seqs_):
        L=max(len(s),1)
        for c in s:
            if c in AA: aac[i,AA.index(c)]+=1/L
            for gi,(gn,ch) in enumerate(GROUPS.items()):
                if c in ch: grp[i,gi]+=1/L
        extra[i,0]=L/50; extra[i,1]=sum(1 for c in s if c in'KRH')/L
        extra[i,2]=sum(1 for c in s if c in'DE')/L; extra[i,3]=sum(1 for c in s if c in'AILMFWV')/L
        extra[i,4]=sum(1 for c in s if c in'FWY')/L
    return np.concatenate([aac,grp,extra],1).astype(np.float32)
Fh = bio_feat(seqs); Fv = bio_feat([str(s) for s in np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["seqs"]])
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
Xh = np.concatenate([np.concatenate([zsc(ld(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc", t, "embeddings.npz"))) for t in TOWERS], 1), Fh[:, kb]], 1).astype(np.float32)

def comp21(seqs_):
    X = np.zeros((len(seqs_), 21))
    for i, s in enumerate(seqs_):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s)/50
    return X/np.clip(X[:, :20].sum(1, keepdims=True), 1e-9, None)
Xc = comp21(seqs)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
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

# ---------- 2. honest grouped internal ----------
print("== GroupKFold(544 segments) internal ==", flush=True)
gkf = GroupKFold(5)
oof_bin = np.zeros(len(Y), dtype=np.float32)
for tr, te in gkf.split(Xh, B, groups=seg_id):
    torch.manual_seed(0)
    net = build_net(Xh.shape[1])
    train_full(net, Xh[tr], B[tr])
    oof_bin[te] = predict(net, Xh[te])
g_auc = float(roc_auc_score(B.astype(int), oof_bin))
ths = np.quantile(oof_bin, np.linspace(0.15,0.85,15))
g_mcc = float(max(matthews_corrcoef(B.astype(int), (oof_bin>=t).astype(int)) for t in ths))
g_rho = float(spearmanr(Y, oof_bin)[0])
print("GROUPED internal: AUROC=%.4f MCC=%.4f rho=%.4f" % (g_auc, g_mcc, g_rho), flush=True)

# classical baselines under same grouped splits
rf_aucs, hgb_aucs, ridge_rhos = [], [], []
oof_rf = np.zeros(len(Y)); oof_hgb = np.zeros(len(Y)); oof_rg = np.zeros(len(Y))
for tr, te in gkf.split(Xc, B, groups=seg_id):
    rf = RandomForestClassifier(n_estimators=500, random_state=0, n_jobs=16).fit(Xc[tr], B[tr])
    oof_rf[te] = rf.predict_proba(Xc[te])[:, 1]
    hgb = HistGradientBoostingClassifier(random_state=0).fit(Xc[tr], B[tr])
    oof_hgb[te] = hgb.predict_proba(Xc[te])[:, 1]
    rg = Ridge(alpha=1.0).fit(Xc[tr], Y[tr])
    oof_rg[te] = rg.predict(Xc[te])
rf_auc = float(roc_auc_score(B.astype(int), oof_rf))
hgb_auc = float(roc_auc_score(B.astype(int), oof_hgb))
rg_rho = float(spearmanr(Y, oof_rg)[0])
print("GROUPED baselines: RF=%.4f HGB=%.4f | Ridge rho=%.4f" % (rf_auc, hgb_auc, rg_rho), flush=True)

# ---------- 4. within-segment DMS protocol ----------
print("== within-segment DMS (per-segment KFold, embedding model) ==", flush=True)
seg_sizes = np.bincount(seg_id, minlength=len(segs))
dms_aucs, dseg_rhos = [], []
oof_dms = np.zeros(len(Y))
big = np.where(seg_sizes >= 40)[0]
for si in big:
    idx = np.where(seg_id == si)[0]
    kf = KFold(5, shuffle=True, random_state=0)
    for tr, te in kf.split(idx):
        torch.manual_seed(0)
        net = build_net(Xh.shape[1])
        train_full(net, Xh[idx[tr]], B[idx[tr]])
        oof_dms[idx[te]] = predict(net, Xh[idx[te]])
for si in big:
    idx = np.where(seg_id == si)[0]
    if len(np.unique(B[idx])) < 2: continue
    dms_aucs.append(roc_auc_score(B[idx].astype(int), oof_dms[idx]))
    dseg_rhos.append(spearmanr(Y[idx], oof_dms[idx])[0])
print("within-segment DMS: median AUROC=%.4f (n=%d segs), median rho=%.4f" %
      (float(np.median(dms_aucs)), len(dms_aucs), float(np.nanmedian(dseg_rhos))), flush=True)

# ---------- 3. model-vs-experiment ----------
print("== model-vs-alanine-scan validation ==", flush=True)
# per-segment corr between grouped-OOF model pred and observed Y across variants
seg_rho_grouped = []
for si in big:
    idx = np.where(seg_id == si)[0]
    rr = spearmanr(oof_bin[idx], Y[idx])[0]
    if np.isfinite(rr): seg_rho_grouped.append(rr)
# codon-level: predicted effect vs observed effect
pred_eff, obs_eff = [], []
wild_rows = np.where(np.array(prefix) != None)[0]  # placeholder; wildtypes identified per segment by max Y? No -> use scan id
# rebuild scan ids
scans = []
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    scans.append(parts[1] if len(parts) >= 3 else "NA")
scans = np.array(scans)
for si in big:
    idx = np.where(seg_id == si)[0]
    wt = idx[scans[idx] == "wildtype"]
    if len(wt) == 0: continue
    p_wt = oof_bin[wt[0]]; y_wt = Y[wt[0]]
    for i in idx:
        sc = scans[i]
        if sc == "wildtype" or not sc.startswith("A"): continue
        try: codon = int(sc[1:])
        except: continue
        pred_eff.append(oof_bin[i] - p_wt)
        obs_eff.append(Y[i] - y_wt)
val_r, val_p = spearmanr(pred_eff, obs_eff)
print("codon-level model-vs-scan effect: Spearman=%.4f (n=%d variants)" % (val_r, len(pred_eff)), flush=True)

out = {
  "rows": len(seqs), "segments": len(segs),
  "internal_row_split_old_AUROC": 0.9863,
  "internal_grouped_honest": {"AUROC": g_auc, "MCC": g_mcc, "rho": g_rho},
  "grouped_baselines": {"RF_comp21": rf_auc, "HGB_comp21": hgb_auc, "Ridge_rho": rg_rho},
  "within_segment_DMS": {"median_AUROC": float(np.median(dms_aucs)), "n_segments": len(dms_aucs),
                          "median_rho": float(np.nanmedian(dseg_rhos))},
  "model_vs_alanine_scan": {"codon_effect_spearman": float(val_r), "n_variants": len(pred_eff),
                             "p_value": float(val_p),
                             "per_segment_rho_median_grouped": float(np.median(seg_rho_grouped))},
}
json.dump(out, open(OUT + "/internal_grouped_fix.json", "w"), indent=1)
np.savez_compressed(OUT + "/peds_oof_preds.npz", oof_grouped=oof_bin, oof_dms=oof_dms,
                    seg_id=seg_id, prefix=prefix.astype(object), Y=Y)
print("WROTE internal_grouped_fix.json (%.1f min)" % ((time.time()-t0)/60))
