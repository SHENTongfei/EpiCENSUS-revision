# -*- coding: utf-8 -*-
"""Redo ALL VRC mining on corrected protein data (vrc2) + grouped-trained hfc re-check.
- P3 VRC2 nets (5 seeds), IG (captum) full + per-genus (CMV/EBV/Entero)
- SHAP DeepExplainer + IG/SHAP concordance
- concept mapping (top dims vs peptide physics)
- calibration weight delta (pre vs post)
- L1 surrogate rules
- hfc attribution re-check with segment-grouped-trained net
Outputs: results/interp/vrc2_*.json, hfc_recheck.json"""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
import torch, torch.nn as nn
import torch.nn.functional as F
from captum.attr import IntegratedGradients
import shap
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
DIM = {"prot_t5_xl":1024,"esm2_650M":1280,"esm2_150M":640,"esm2_35M":480,"ankh_base":768,"esm2_3B":2560}
AA20 = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
R = r"C:/EpiPrev/results"
OUT = R + "/interp"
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

print("loading...", flush=True)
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
Bv = (Yv >= 0.01).astype(np.float32)
Fh_b = bio27(seqs_h); Fv_b = bio27(seqs_v)
shift = np.abs(Fh_b.mean(0)-Fv_b.mean(0))/(Fh_b.std(0)+Fv_b.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)
Xh = np.concatenate([Eh, Fh_b[:, kb]], 1).astype(np.float32)
Xv = np.concatenate([Ev, Fv_b[:, kb]], 1).astype(np.float32)
TOWER_OFF = {}
off = 0
for t in TOWERS:
    TOWER_OFF[t] = (off, off+DIM[t]); off += DIM[t]
BIO_OFF = (off, off+int(kb.sum()))
BIO_NAMES = (["AAC_"+a for a in AA20] + ["GRP_"+g for g in GROUPS] +
             ["LEN/50","pos_charge_frac","neg_charge_frac","hydro_frac","arom_frac"])
KB_NAMES = [BIO_NAMES[i] for i in np.where(kb)[0]]
FEAT_NAMES = (["%s:%d" % (t, i) for t in TOWERS for i in range(DIM[t])] + KB_NAMES)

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

# ---- 5-seed P3 VRC2 nets ----
print("training VRC2 P3 nets...", flush=True)
nets = []
snaps = {}
rng = np.random.RandomState(42)
fi = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ti = np.setdiff1d(np.arange(len(Yv)), fi)
for sd in range(5):
    torch.manual_seed(sd)
    net = Net(Xh.shape[1])
    train_pre(net, Xh, Bh)
    if sd == 0:
        snaps["pre"] = net.net[0].weight.detach().cpu().numpy().copy()
    shrink_perturb(net, 0.7, 0.05)
    train_ft(net, Xv[fi], Bv[fi])
    if sd == 0:
        snaps["cal"] = net.net[0].weight.detach().cpu().numpy().copy()
    nets.append(net)

net0 = nets[0]
genus_t = genus[ti]

# ---- IG full + per-genus ----
print("IG full + per-genus...", flush=True)
ig = IntegratedGradients(net0)
def ig_mean(Xsub):
    atts = []
    for s in range(0, len(Xsub), 512):
        xb = torch.tensor(Xsub[s:s+512], device=DEV)
        atts.append(ig.attribute(xb, baselines=torch.zeros_like(xb), n_steps=32).detach().cpu().numpy())
    return np.concatenate(atts, 0)

Xt = Xv[ti]
a_full = np.abs(ig_mean(Xt)).mean(0)
tower_full = {t: float(a_full[o0:o1].sum()) for t, (o0, o1) in TOWER_OFF.items()}
tt = sum(tower_full.values()); tower_full = {k: v/tt for k, v in tower_full.items()}
print("  full towers:", {k: round(v,3) for k, v in tower_full.items()}, flush=True)

per_genus = {}
for gname in ["Cytomegalovirus", "Lymphocryptovirus", "Enterovirus"]:
    mask = genus_t == gname
    if mask.sum() < 100: continue
    ag = np.abs(ig_mean(Xt[mask])).mean(0)
    tg = {t: float(ag[o0:o1].sum()) for t, (o0, o1) in TOWER_OFF.items()}
    tg = {k: v/sum(tg.values()) for k, v in tg.items()}
    per_genus[gname] = {"tower_profile_norm": tg, "n": int(mask.sum())}
    print("  %s towers: %s" % (gname, {k: round(v,3) for k, v in tg.items()}), flush=True)

bio_abs = {n: float(v) for n, v in zip(KB_NAMES, a_full[BIO_OFF[0]:BIO_OFF[1]])}
json.dump({"tower_profile_norm": tower_full, "bio_abs": bio_abs, "per_genus": per_genus,
           "dim_abs": a_full.tolist()},
          open(OUT + "/vrc2_attribution.json", "w"), indent=1)

# ---- SHAP ----
print("SHAP...", flush=True)
Xs = Xt
bg = torch.tensor(Xs[np.random.RandomState(0).choice(len(Xs), 300, replace=False)], device=DEV)
ex = shap.DeepExplainer(net0, bg)
sv = ex.shap_values(torch.tensor(Xs, device=DEV), check_additivity=False)
sv = np.asarray(sv[0] if isinstance(sv, list) else sv)
if sv.ndim == 3: sv = sv[..., 0]
ma = np.abs(sv).mean(0)
tsh = {t: float(ma[o0:o1].sum()) for t, (o0, o1) in TOWER_OFF.items()}
tsh = {k: v/sum(tsh.values()) for k, v in tsh.items()}
conc = float(spearmanr(ma, a_full)[0])
print("  IG-SHAP concordance %.3f" % conc, flush=True)
json.dump({"tower_profile_norm": tsh, "ig_shap_spearman": conc,
           "top30": [{"feat": FEAT_NAMES[j], "v": float(ma[j])} for j in np.argsort(-ma)[:30]]},
          open(OUT + "/vrc2_shap.json", "w"), indent=1)

# ---- concept mapping ----
print("concept mapping...", flush=True)
def peptide_props(seqs_):
    n=len(seqs_); cols={"LEN":np.zeros(n),"net_charge":np.zeros(n),"hydro":np.zeros(n),
                        "arom":np.zeros(n),"polar":np.zeros(n)}
    for i,s in enumerate(seqs_):
        L=max(len(s),1)
        cols["LEN"][i]=L
        cols["net_charge"][i]=(sum(s.count(c) for c in "KRH")-sum(s.count(c) for c in "DE"))/L
        cols["hydro"][i]=sum(s.count(c) for c in "AILMFWV")/L
        cols["arom"][i]=sum(s.count(c) for c in "FWY")/L
        cols["polar"][i]=sum(s.count(c) for c in "NQST")/L
    return cols
props = peptide_props([seqs_v[i] for i in ti])
top_dims = np.argsort(-a_full)[:50]
agg = {pn: [] for pn in props}
for di in top_dims:
    em = Xt[:, di]
    for pn, pv in props.items():
        if np.std(pv) < 1e-9 or np.std(em) < 1e-9: continue
        rr = spearmanr(em, pv)[0]
        if np.isfinite(rr): agg[pn].append(abs(float(rr)))
agg = {k: (float(np.mean(v)) if v else 0.0) for k, v in agg.items()}
json.dump({"top50_dims_mean_abs_corr_to_physics": agg, "top50_dims": [int(x) for x in top_dims]},
          open(OUT + "/vrc2_concept.json", "w"), indent=1)
print("  VRC2 reads:", {k: round(v,3) for k, v in sorted(agg.items(), key=lambda kv:-kv[1])}, flush=True)

# ---- calibration delta ----
W0 = snaps["pre"]; W1 = snaps["cal"]
move = np.abs(W1 - W0).mean(0)
ovl = len(set(np.argsort(-a_full)[:200]) & set(np.argsort(-move)[:200]))
tmv = {t: float(move[o0:o1].mean()) for t, (o0, o1) in TOWER_OFF.items()}
tmv = {k: v/sum(tmv.values()) for k, v in tmv.items()}
json.dump({"calibration_move_towers_norm": tmv, "top200_attr_vs_move_overlap": ovl},
          open(OUT + "/vrc2_calibration_delta.json", "w"), indent=1)
print("  move:", {k: round(v,3) for k, v in tmv.items()}, "overlap:", ovl, flush=True)

# ---- L1 rules ----
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
p_model = predict(net0, Xt)
ybin = (p_model >= np.quantile(p_model, 0.8)).astype(int)
lr = LogisticRegression(penalty="l1", solver="liblinear", C=0.15).fit(StandardScaler().fit_transform(Fv_b[ti][:, kb]), ybin)
coefs = {n: float(c) for n, c in zip(KB_NAMES, lr.coef_[0]) if abs(c) > 0.05}
fid = float(roc_auc_score(ybin, lr.decision_function(StandardScaler().fit_transform(Fv_b[ti][:, kb])))) if False else None
from sklearn.metrics import roc_auc_score as _ras
fid = float(_ras(ybin, lr.decision_function(StandardScaler().fit_transform(Fv_b[ti][:, kb]))))
json.dump({"surrogate_AUROC_vs_model": fid, "nonzero_rules": dict(sorted(coefs.items(), key=lambda kv:-abs(kv[1]))[:12])},
          open(OUT + "/vrc2_l1_rules.json", "w"), indent=1)
print("  L1 fid=%.3f top %s" % (fid, list(coefs.items())[:4]), flush=True)

# ---- hfc grouped-trained attribution re-check ----
print("hfc grouped-net re-check...", flush=True)
from sklearn.model_selection import GroupKFold
prefix = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s: i for i, s in enumerate(sorted(set(prefix.tolist())))}
groups = np.array([seg_ix[p] for p in prefix.tolist()])
gkf = GroupKFold(5)
tr_all, te_all = next(gkf.split(Xh, Bh, groups=groups))
torch.manual_seed(0)
hnet = Net(Xh.shape[1])
train_pre(hnet, Xh[tr_all], Bh[tr_all])
shrink_perturb(hnet, 0.7, 0.05)
train_ft(hnet, Xh[tr_all], Bh[tr_all])
ig2 = IntegratedGradients(hnet)
a2 = []
Xt2 = Xh[te_all]
for s in range(0, len(Xt2), 512):
    xb = torch.tensor(Xt2[s:s+512], device=DEV)
    a2.append(ig2.attribute(xb, baselines=torch.zeros_like(xb), n_steps=32).detach().cpu().numpy())
a2 = np.abs(np.concatenate(a2, 0)).mean(0)
t2 = {t: float(a2[o0:o1].sum()) for t, (o0, o1) in TOWER_OFF.items()}
t2 = {k: v/sum(t2.values()) for k, v in t2.items()}
json.dump({"grouped_trained_hfc_tower_profile": t2,
           "note": "hfc attribution with segment-grouped-trained net (replaces row-split-trained)"},
          open(OUT + "/hfc_recheck.json", "w"), indent=1)
print("  hfc grouped towers:", {k: round(v,3) for k, v in t2.items()}, flush=True)
print("ALL DONE (%.1f min)" % ((time.time()-t0)/60))
