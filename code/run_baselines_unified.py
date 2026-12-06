# -*- coding: utf-8 -*-
"""
Unified baseline re-runner: all baselines under identical P3 protocol
on VRC2 (80% held-out) and MyImm (80% held-out).
Outputs: C:/EpiPrev/results/unified_baselines.json
"""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
AA20 = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
t0 = time.time()

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def load_concat(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS], 1).astype(np.float32)

def bio_feat(seqs):
    n=len(seqs); aac=np.zeros((n,20)); grp=np.zeros((n,len(GROUPS))); extra=np.zeros((n,5))
    for i,s in enumerate(seqs):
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
    f = []; L = max(len(seq), 1)
    for sc, chars in [("hydro","AILMFWV"),("polar","NQST"),("pos","KRH"),("neg","DE")]:
        f.append(sum(seq.count(c) for c in chars)/L)
    for aa in AA20: f.append(seq.count(aa)/L)
    return f

# Load data - CORRECT FILENAMES
print("loading data...", flush=True)
dh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs_h = [str(s) for s in dh["seqs"]]
Yh = dh["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)

dv = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)
seqs_v = [str(s) for s in dv["seqs"]]
Yv = dv["Y"].astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
genus_v = np.array([str(x) for x in dv["genus"]])

dm = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)
seqs_m = [str(s) for s in dm["seqs"]]
Ym = dm["Y"].astype(np.float32)
Bm = (Ym >= np.quantile(Ym, 0.80)).astype(np.float32)

# Load embeddings
Ev = load_concat(r"C:/EpiPrev/data/vrc2_embeddings/vrc2")
Em = load_concat(r"C:/EpiPrev/data/myimm_embeddings/myimm")
Eh = load_concat(r"C:/EpiPrev/data/hfc_embeddings/hfc")

# Build features
Fv = bio_feat(seqs_v); Fm = bio_feat(seqs_m); Fh = bio_feat(seqs_h)
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)

Xv = np.concatenate([Ev, Fv[:, kb]], 1).astype(np.float32)
Xm = np.concatenate([Em, Fm[:, kb]], 1).astype(np.float32)
Xh = np.concatenate([Eh, Fh[:, kb]], 1).astype(np.float32)

# Split
rng = np.random.RandomState(42)
fi_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ti_v = np.setdiff1d(np.arange(len(Yv)), fi_v)
fi_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
ti_m = np.setdiff1d(np.arange(len(Ym)), fi_m)

# Dolphyn features
print("building Dolphyn features...", flush=True)
Dv_full = np.array([dolphyn_features(s) for s in seqs_v], dtype=np.float32)
Dm_full = np.array([dolphyn_features(s) for s in seqs_m], dtype=np.float32)
Dv_full = ((Dv_full - Dv_full.mean(0))/(Dv_full.std(0)+1e-8)).astype(np.float32)
Dm_full = ((Dm_full - Dm_full.mean(0))/(Dm_full.std(0)+1e-8)).astype(np.float32)

# Composition features
def comp_features(seqs):
    n = len(seqs)
    feats = np.zeros((n, 21))
    for i, s in enumerate(seqs):
        L = max(len(s), 1)
        for j, aa in enumerate(AA20):
            feats[i, j] = s.count(aa) / L
        feats[i, 20] = L / 50.0
    return feats
Cv = comp_features(seqs_v); Cm = comp_features(seqs_m); Ch = comp_features(seqs_h)

def eval_metrics(y_bin, y_reg, p, tag):
    auc = roc_auc_score(y_bin.astype(int), p)
    ths = np.quantile(p, np.linspace(0.15, 0.85, 15))
    mcc = max(matthews_corrcoef(y_bin.astype(int), (p>=t).astype(int)) for t in ths)
    rho = spearmanr(y_reg, p)[0]
    th_y = np.quantile(y_reg, 0.90); y_top = (y_reg >= th_y).astype(int)
    o = np.argsort(-p); k10 = max(int(len(y_reg)*0.10), 1)
    ef = y_top[o[:k10]].mean() / max(y_top.mean(), 1e-9)
    print("  %-30s AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f" % (tag, auc, mcc, rho, ef), flush=True)
    return {"AUROC": float(auc), "MCC": float(mcc), "rho": float(rho), "EF@10": float(ef)}

def run_classifier(name, X_tr, y_tr, X_te, y_bin, y_reg, tag):
    print("  Running %s..." % name, flush=True)
    models = {
        "RandomForest": RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1),
        "HistGradientBoosting": HistGradientBoostingClassifier(max_iter=100, random_state=42),
        "SVM": SVC(kernel='rbf', probability=True, random_state=42, C=1.0),
        "MLP": __import__('sklearn.neural_network').neural_network.MLPClassifier(hidden_layer_sizes=(128,64), max_iter=500, random_state=42),
        "Logistic": LogisticRegression(max_iter=1000, random_state=42),
        "kNN": KNeighborsClassifier(n_neighbors=5),
        "Ridge": Ridge(alpha=1.0),
        "GaussianNB": GaussianNB(),
    }
    m = models[name]
    m.fit(X_tr, y_tr)
    if hasattr(m, 'predict_proba'):
        p = m.predict_proba(X_te)[:, 1]
    else:
        p = m.predict(X_te)
    return eval_metrics(y_bin, y_reg, p, tag)

# EpiCENSUS (P3 protocol, 5 seeds)
print("EpiCENSUS (P3) ...", flush=True)
class Net(nn.Module):
    def __init__(self, d_in):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in,256),nn.ReLU(),nn.Dropout(0.35),
                                 nn.Linear(256,128),nn.ReLU(),nn.Dropout(0.175),
                                 nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1))
    def forward(self, x): return self.net(x)
def train_p3(X_tr, y_tr, X_te):
    net = Net(X_tr.shape[1]).to(DEV)
    opt = torch.optim.AdamW(net.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 250)
    Xt = torch.tensor(X_tr, device=DEV); yt = torch.tensor(y_tr, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(250):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:4096]
        loss = F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    with torch.no_grad():
        for p in net.parameters():
            p.mul_(0.7).add_(torch.randn_like(p)*0.05)
    opt2 = torch.optim.AdamW(net.parameters(), lr=1e-4, weight_decay=1e-3)
    sched2 = torch.optim.lr_scheduler.CosineAnnealingLR(opt2, 100)
    Xft = torch.tensor(X_tr, device=DEV); yft = torch.tensor(y_tr, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(100):
        net.train(); opt2.zero_grad()
        loss = F.binary_cross_entropy_with_logits(net(Xft), yft)
        loss.backward(); opt2.step(); sched2.step()
    net.eval()
    with torch.no_grad():
        return torch.sigmoid(net(torch.tensor(X_te, device=DEV))).cpu().numpy().ravel()

p_epi = []
for sd in range(5):
    torch.manual_seed(sd)
    p_epi.append(train_p3(Xh[fi_v], Bh[fi_v], Xv[ti_v]))
p_e = np.mean(p_epi, 0)
vrc_e = eval_metrics(Bv[ti_v], Yv[ti_v], p_e, "EpiCENSUS(VRC2)")

p_e2 = []
for sd in range(5):
    torch.manual_seed(sd)
    p_e2.append(train_p3(Xh[fi_m], Bh[fi_m], Xm[ti_m]))
p_e2 = np.mean(p_e2, 0)
myimm_e = eval_metrics(Bm[ti_m], Ym[ti_m], p_e2, "EpiCENSUS(MyImm)")

# Internal grouped CV (544 segments)
print("EpiCENSUS internal grouped CV...", flush=True)
from sklearn.model_selection import GroupKFold
prefix = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s:i for i,s in enumerate(sorted(set(prefix)))}
groups = np.array([seg_ix[p] for p in prefix])
gkf = GroupKFold(5)
int_aucs = []
for tr, te in gkf.split(Xh, Bh, groups=groups):
    ps = []
    for sd in range(3):
        torch.manual_seed(sd)
        ps.append(train_p3(Xh[tr], Bh[tr], Xh[te]))
    int_aucs.append(roc_auc_score(Bh[te].astype(int), np.mean(ps,0)))
vrc_internal = {"AUROC": float(np.mean(int_aucs)), "MCC": None, "rho": None, "EF@10": None}

# Classical baselines
print("Classical baselines VRC2...", flush=True)
vrc_bl = {}
for name in ["RandomForest","HistGradientBoosting","SVM","MLP","Logistic","kNN","Ridge","GaussianNB"]:
    vrc_bl[name] = run_classifier(name, Cv[fi_v], Bv[fi_v], Cv[ti_v], Bv[ti_v], Yv[ti_v], "%s(VRC2)" % name)

print("Classical baselines MyImm...", flush=True)
myimm_bl = {}
for name in ["RandomForest","HistGradientBoosting","SVM","MLP","Logistic","kNN","Ridge","GaussianNB"]:
    myimm_bl[name] = run_classifier(name, Cm[fi_m], Bm[fi_m], Cm[ti_m], Bm[ti_m], Ym[ti_m], "%s(MyImm)" % name)

# HGB embedding-fed
print("HGB embedding-fed...", flush=True)
hgb = HistGradientBoostingClassifier(max_iter=100, random_state=42)
hgb.fit(Xh[fi_v], Bh[fi_v])
hgb_e_vrc = eval_metrics(Bv[ti_v], Yv[ti_v], hgb.predict_proba(Xh[ti_v])[:,1], "HGB-emb(VRC2)")
hgb.fit(Xh[fi_m], Bh[fi_m])
hgb_e_myimm = eval_metrics(Bm[ti_m], Ym[ti_m], hgb.predict_proba(Xh[ti_m])[:,1], "HGB-emb(MyImm)")

# Dolphyn-RF
print("Dolphyn-RF...", flush=True)
drf = RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=-1)
drf.fit(Dv_full[fi_v], Bv[fi_v])
drf_vrc = eval_metrics(Bv[ti_v], Yv[ti_v], drf.predict_proba(Dv_full[ti_v])[:,1], "Dolphyn-RF(VRC2)")
drf.fit(Dm_full[fi_m], Bm[fi_m])
drf_myimm = eval_metrics(Bm[ti_m], Ym[ti_m], drf.predict_proba(Dm_full[ti_m])[:,1], "Dolphyn-RF(MyImm)")

out = {
    "vrc2": {"EpiCENSUS": vrc_e, **vrc_bl, "HGB-emb": hgb_e_vrc, "Dolphyn-RF": drf_vrc},
    "myimm": {"EpiCENSUS": myimm_e, **myimm_bl, "HGB-emb": hgb_e_myimm, "Dolphyn-RF": drf_myimm},
    "internal": {"EpiCENSUS": vrc_internal},
    "metadata": {"split_seed": 42, "calib": "20%", "held": "80%", "protocol": "P3",
                 "time_min": round((time.time()-t0)/60, 1)}
}
json.dump(out, open(r"C:/EpiPrev/results/unified_baselines.json","w"), indent=1)
print("WROTE unified_baselines.json (%.1f min)" % ((time.time()-t0)/60))
