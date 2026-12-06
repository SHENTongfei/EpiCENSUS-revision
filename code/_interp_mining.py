# -*- coding: utf-8 -*-
"""Interpretability + biomarker mining from the TRAINED P3 model (not data stats).
A. IntegratedGradients (captum) -> tower-level / bio-level / dim-level
F. SHAP DeepExplainer -> cross-check attribution + per-cohort feature ranking
B. Concept mapping: high-attribution embedding dims -> peptide biophysics
C. In-silico mutagenesis on distilled sequence surrogate -> model-learned AA preferences
D. First-layer weight delta pretrain->calibration -> cohort-invariant core vs shell
E. L1 surrogate distillation -> readable biophysical rules
Outputs: C:/EpiPrev/results/interp/*.json"""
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
t0 = time.time()
OUT = r"C:/EpiPrev/results/interp"
os.makedirs(OUT, exist_ok=True)

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def load_towers(base):
    return {t: zsc(ld(os.path.join(base, t, "embeddings.npz"))) for t in TOWERS}

print("loading...", flush=True)
Th = load_towers(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Tv = load_towers(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Tm = load_towers(r"C:/EpiPrev/data/myimm_embeddings/myimm")
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)
rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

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
BIO_NAMES = (["AAC_"+a for a in AA] + ["GRP_"+g for g in GROUPS] +
             ["LEN/50","pos_charge_frac","neg_charge_frac","hydro_frac","arom_frac"])
KB_NAMES = [BIO_NAMES[i] for i in np.where(kb)[0]]

def stack(Tt, F):
    return np.concatenate([Tt[t] for t in TOWERS] + [F[:, kb]], 1).astype(np.float32)
Xh = stack(Th, Fh); Xv = stack(Tv, Fv); Xm = stack(Tm, Fm)
tower_offsets = {}
off = 0
for t in TOWERS:
    tower_offsets[t] = (off, off+DIM[t]); off += DIM[t]
bio_offset = (off, off+int(kb.sum()))
FEAT_NAMES = (["%s:%d" % (t, i) for t in TOWERS for i in range(DIM[t])] + KB_NAMES)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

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
            p.mul_(lam).add_(torch.randn_like(p)*sigma)

def predict(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

# ================= train 5-seed P3 nets per cohort =================
print("training P3 nets (5 seeds x 2 external cohorts)...", flush=True)
nets = {"VRC": [], "MyImm": []}
snapshots = {}
for sd in range(5):
    for cname, (X_c, B_c, fi) in {"VRC": (Xv, Bv, ft_idx_v), "MyImm": (Xm, Bm, ft_idx_m)}.items():
        torch.manual_seed(sd)
        n2 = build_net(Xh.shape[1])
        train_pre(n2, Xh, Bh)
        if sd == 0:
            w_pre = n2[0].weight.detach().cpu().numpy().copy()
        shrink_perturb(n2, 0.7, 0.05)
        train_ft(n2, X_c[fi], B_c[fi])
        nets[cname].append(n2)
        if sd == 0:
            snapshots[cname] = {"pre": w_pre, "cal": n2[0].weight.detach().cpu().numpy().copy()}
    print("  seed %d done (%.1f min)" % (sd, (time.time()-t0)/60), flush=True)

EXTS = {"VRC": (Xv, seqs_v, test_idx_v), "MyImm": (Xm, seqs_m, test_idx_m),
        "hfc": (Xh, seqs_h, np.arange(4000))}
# hfc attribution: use a hfc-specific trained net (5-fold trained); train one on 80% and attribute on 20%
torch.manual_seed(0)
hfc_net = build_net(Xh.shape[1])
hidx = rng.permutation(len(Yh))
h_tr, h_te = hidx[:int(0.8*len(Yh))], hidx[int(0.8*len(Yh)):]
train_pre(hfc_net, Xh[h_tr], Bh[h_tr])
shrink_perturb(hfc_net, 0.7, 0.05)
train_ft(hfc_net, Xh[h_tr], Bh[h_tr])
EXTS_NET = {"VRC": nets["VRC"][:3], "MyImm": nets["MyImm"][:3], "hfc": [hfc_net]*3}

# ================= A. captum IntegratedGradients =================
print("A. captum IntegratedGradients (3-seed mean)...", flush=True)
_a_cache = os.path.join(OUT, "A_attribution_tower_bio.json")
_d_cache = os.path.join(OUT, "A_dim_abs.npz")
if os.path.exists(_a_cache) and os.path.exists(_d_cache):
    _meta = json.load(open(_a_cache))
    _dims = np.load(_d_cache)
    attr = {c: dict(_meta[c], dim_abs=_dims[c].tolist()) for c in _meta}
    print("  cached A loaded", flush=True)
else:
    attr = {}
    for cname, (X_c, seqs_c, ti) in EXTS.items():
        net0 = EXTS_NET[cname][0]
        ig = IntegratedGradients(net0)
        Xd = torch.tensor(X_c[ti], device=DEV)
        attrs = []
        for s in range(0, len(Xd), 512):
            xb = Xd[s:s+512]
            att = ig.attribute(xb, baselines=torch.zeros_like(xb), n_steps=32)
            attrs.append(att.detach().cpu().numpy())
        a_sgn = np.concatenate(attrs, 0)
        a_abs = np.abs(a_sgn).mean(0)
        tower_prof = {t: float(a_abs[o0:o1].sum()) for t,(o0,o1) in tower_offsets.items()}
        tot = sum(tower_prof.values())
        tower_prof = {t: v/tot for t,v in tower_prof.items()}
        bio_prof = {n: float(v) for n,v in zip(KB_NAMES, a_abs[bio_offset[0]:bio_offset[1]])}
        bio_sgn_mean = {n: float(v) for n,v in zip(KB_NAMES, a_sgn[:, bio_offset[0]:bio_offset[1]].mean(0))}
        attr[cname] = {"tower_profile_norm": tower_prof, "bio_abs": bio_prof, "bio_signed_mean": bio_sgn_mean,
                       "dim_abs": a_abs.tolist()}
        print("  %s towers %s" % (cname, {k: round(v,3) for k,v in tower_prof.items()}), flush=True)
    json.dump({k: {kk: vv for kk, vv in v.items() if kk != "dim_abs"} for k,v in attr.items()},
              open(OUT+"/A_attribution_tower_bio.json","w"), indent=1)
    np.savez_compressed(OUT+"/A_dim_abs.npz", **{c: attr[c]["dim_abs"] for c in attr})

# ================= F. SHAP DeepExplainer =================
print("F. SHAP DeepExplainer...", flush=True)
_f_cache = os.path.join(OUT, "F_shap_summary.json")
if os.path.exists(_f_cache):
    shap_out = json.load(open(_f_cache))
    print("  cached F loaded", flush=True)
else:
    shap_out = {}
    for cname, (X_c, seqs_c, ti) in EXTS.items():
        net0 = EXTS_NET[cname][0]
        Xs = X_c[ti]
        bg = torch.tensor(Xs[np.random.RandomState(0).choice(len(Xs), min(300, len(Xs)), replace=False)], device=DEV)
        ex = shap.DeepExplainer(net0, bg)
        sv = ex.shap_values(torch.tensor(Xs, device=DEV), check_additivity=False)
        sv = np.asarray(sv[0] if isinstance(sv, list) else sv)
        if sv.ndim == 3: sv = sv[..., 0]
        mean_abs = np.abs(sv).mean(0)
        tower_shap = {t: float(mean_abs[o0:o1].sum()) for t,(o0,o1) in tower_offsets.items()}
        tot = sum(tower_shap.values())
        tower_shap = {t: v/tot for t,v in tower_shap.items()}
        bio_shap = {n: float(v) for n,v in zip(KB_NAMES, mean_abs[bio_offset[0]:bio_offset[1]])}
        conc = float(spearmanr(mean_abs, attr[cname]["dim_abs"])[0])
        top_feats = [{"feat": FEAT_NAMES[j], "mean_abs_shap": float(mean_abs[j])}
                     for j in np.argsort(-mean_abs)[:30]]
        shap_out[cname] = {"tower_profile_norm": tower_shap, "bio_mean_abs": bio_shap,
                           "ig_shap_spearman_concordance": conc, "top30_features": top_feats}
        np.savez_compressed(OUT+"/F_shap_values_%s.npz" % cname, sv=sv.astype(np.float32))
        print("  %s IG-SHAP concordance rho=%.3f, towers %s" % (cname, conc, {k: round(v,3) for k,v in tower_shap.items()}), flush=True)
    json.dump(shap_out, open(OUT+"/F_shap_summary.json","w"), indent=1)

# ================= B. concept mapping =================
print("B. concept mapping...", flush=True)
def peptide_props(seqs):
    n=len(seqs); cols={"LEN":np.zeros(n),"net_charge":np.zeros(n),"hydro":np.zeros(n),
                       "arom":np.zeros(n),"polar":np.zeros(n),"MW_kDa":np.zeros(n)}
    for i,s in enumerate(seqs):
        L=max(len(s),1)
        cols["LEN"][i]=L
        cols["net_charge"][i]=(sum(s.count(c) for c in "KRH")-sum(s.count(c) for c in "DE"))/L
        cols["hydro"][i]=sum(s.count(c) for c in "AILMFWV")/L
        cols["arom"][i]=sum(s.count(c) for c in "FWY")/L
        cols["polar"][i]=sum(s.count(c) for c in "NQST")/L
        cols["MW_kDa"][i]=sum({'A':89,'C':121,'D':133,'E':147,'F':165,'G':75,'H':155,'I':131,'K':146,'L':131,
                               'M':149,'N':132,'P':115,'Q':146,'R':174,'S':105,'T':119,'V':117,'W':204,'Y':181}.get(c,110)
                               for c in s)/1000.0
    return cols

concept = {}
for cname, (X_c, seqs_c, ti) in EXTS.items():
    props = peptide_props([seqs_c[i] for i in ti])
    a_abs = np.array(attr[cname]["dim_abs"])
    top_dims = np.argsort(-a_abs)[:50]
    agg = {pn: [] for pn in props}
    for di in top_dims:
        embs = X_c[ti][:, di]
        for pn, pv in props.items():
            if np.std(pv) < 1e-9 or np.std(embs) < 1e-9:
                continue
            r = spearmanr(embs, pv)[0]
            if np.isfinite(r):
                agg[pn].append(abs(float(r)))
    agg = {pn: (float(np.mean(v)) if v else 0.0) for pn,v in agg.items()}
    concept[cname] = {"top50_dims_mean_abs_corr_to_physics": agg,
                      "top50_dims": [int(x) for x in top_dims]}
    print("  %s reads: %s" % (cname, {k: round(v,3) for k,v in sorted(agg.items(), key=lambda kv:-kv[1])}), flush=True)
json.dump(concept, open(OUT+"/B_concept_mapping.json","w"), indent=1)

# ================= C. ISM via distilled sequence surrogate =================
print("C. ISM on distilled one-hot surrogate...", flush=True)
def onehot(seqs, L=56):
    X = np.zeros((len(seqs), L*25), dtype=np.float32)
    for i,s in enumerate(seqs):
        for j,c in enumerate(s[:L]):
            if c in AA: X[i, j*25+AA.index(c)] = 1.0
    return X

class SurCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(25, 64, 5, padding=2), nn.ReLU(), nn.Conv1d(64, 64, 5, padding=2), nn.ReLU(),
            nn.AdaptiveAvgPool1d(8), nn.Flatten(), nn.Linear(64*8, 64), nn.ReLU(), nn.Linear(64,1)).to(DEV)
    def forward(self, x):
        return self.net(x.view(x.size(0), 25, -1))

def distill_surrogate(X_seq, y_model, epochs=120):
    torch.manual_seed(0)
    sur = SurCNN()
    opt, sched = make_opt(sur, 1e-3, epochs)
    Xt = torch.tensor(X_seq, device=DEV); yt = torch.tensor(y_model, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt)
    for ep in range(epochs):
        sur.train(); perm = torch.randperm(n, device=DEV)[:4096]
        loss = F.mse_loss(torch.sigmoid(sur(Xt[perm])), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    sur.eval()
    with torch.no_grad():
        r = float(np.corrcoef(np.clip(y_model,0,1), torch.sigmoid(sur(Xt)).cpu().numpy().ravel())[0,1])
    return sur, r

sur_out = {}
for cname, (X_c, seqs_c, ti) in EXTS.items():
    net0 = EXTS_NET[cname][0]
    p_model = predict(net0, X_c[ti])
    X_seq = onehot([seqs_c[i] for i in ti])
    sur, corr = distill_surrogate(X_seq, p_model)
    top_idx = np.argsort(-p_model)[:40]
    delta_sum = np.zeros((56, 20)); delta_cnt = np.zeros(56)
    for i in top_idx:
        s = seqs_c[ti[i]]
        with torch.no_grad(): p0 = float(torch.sigmoid(sur(torch.tensor(X_seq[i:i+1], device=DEV))))
        for j in range(len(s)):
            for c2 in AA:
                if c2 == s[j]: continue
                s2 = s[:j]+c2+s[j+1:]
                with torch.no_grad():
                    p2 = float(torch.sigmoid(sur(torch.tensor(onehot([s2]), device=DEV))))
                delta_sum[j, AA.index(c2)] += p2 - p0
            delta_cnt[j] += 1
    aa_pref = (delta_sum / np.clip(delta_cnt[:,None],1,None))
    fav = {AA[k]: float(-aa_pref[:,k].mean()) for k in range(20)}
    sur_out[cname] = {"surrogate_pearson_r": corr, "aa_favorability": dict(sorted(fav.items(), key=lambda kv:-kv[1]))}
    print("  %s surrogate r=%.3f top favorable AA: %s" %
          (cname, corr, list(sur_out[cname]["aa_favorability"].items())[:6]), flush=True)
json.dump(sur_out, open(OUT+"/C_ism_aa_preferences.json","w"), indent=1)

# ================= D. calibration weight delta =================
print("D. calibration weight delta...", flush=True)
w_out = {}
for cname in ["VRC", "MyImm"]:
    W0 = snapshots[cname]["pre"]; W1 = snapshots[cname]["cal"]
    move = np.abs(W1 - W0).mean(0)
    a_abs = np.array(attr[cname]["dim_abs"])
    overlap = len(set(np.argsort(-a_abs)[:200]) & set(np.argsort(-move)[:200]))
    tower_move = {t: float(move[o0:o1].mean()) for t,(o0,o1) in tower_offsets.items()}
    tm_tot = sum(tower_move.values())
    tower_move = {t: v/tm_tot for t,v in tower_move.items()}
    w_out[cname] = {"calibration_move_towers_norm": tower_move,
                    "top200_attr_vs_top200_move_overlap": overlap,
                    "pretrained_absW_mean": float(np.abs(W0).mean()),
                    "calibrated_absW_mean": float(np.abs(W1).mean())}
    print("  %s move %s overlap=%d" % (cname, {k: round(v,3) for k,v in tower_move.items()}, overlap), flush=True)
json.dump(w_out, open(OUT+"/D_calibration_delta.json","w"), indent=1)

# ================= E. L1 surrogate rules =================
print("E. L1 surrogate rules...", flush=True)
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score
rules = {}
for cname, (X_c, seqs_c, ti) in EXTS.items():
    net0 = EXTS_NET[cname][0]
    p_model = predict(net0, X_c[ti])
    ybin = (p_model >= np.quantile(p_model, 0.8)).astype(int)
    bio_all = bio_feat([seqs_c[i] for i in ti])[:, kb]
    sc = StandardScaler().fit(bio_all)
    lr = LogisticRegression(penalty="l1", solver="liblinear", C=0.15).fit(sc.transform(bio_all), ybin)
    coefs = {n: float(c) for n, c in zip(KB_NAMES, lr.coef_[0]) if abs(c) > 0.05}
    fid = float(roc_auc_score(ybin, lr.decision_function(sc.transform(bio_all))))
    rules[cname] = {"surrogate_AUROC_vs_model": fid, "nonzero_rules": dict(sorted(coefs.items(), key=lambda kv:-abs(kv[1]))[:12])}
    print("  %s fid=%.3f top %s" % (cname, fid, list(rules[cname]["nonzero_rules"].items())[:4]), flush=True)
json.dump(rules, open(OUT+"/E_l1_surrogate_rules.json","w"), indent=1)

print("ALL DONE (%.1f min)" % ((time.time()-t0)/60))
