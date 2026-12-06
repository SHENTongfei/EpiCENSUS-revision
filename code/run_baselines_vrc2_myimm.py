# -*- coding: utf-8 -*-
"""Unified baselines re-run under EXACTLY the same protocol as EpiCENSUS.
Uses vrc2_embeddings/vrc2 (corrected) and vrc2_immunoprev.npz (corrected).
Also computes Dolphyn-RF on both external cohorts.
Outputs: results/unified_baselines_vrc2.json and results/unified_baselines_myimm.json"""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
warnings.filterwarnings("ignore")

t0 = time.time()
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
AA20 = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}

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
    """Re-implements Dolphyn 580-dim features: 4 scores + 20 AA freq + 11 DIAMOND freq + 400 dipep + 121 DIAMOND-dipep."""
    f = []
    L = max(len(seq), 1)
    for sc, chars in [("hydro","AILMFWV"),("polar","NQST"),("pos","KRH"),("neg","DE")]:
        f.append(sum(seq.count(c) for c in chars)/L)
    for aa in AA20: f.append(seq.count(aa)/L)
    DIAMONDS = ['K','C','G','H','I','M','F','Y','W','P','S']
    AA_DIAM = {'A':'S','R':'K','N':'K','D':'K','C':'C','Q':'K','E':'K','G':'G','H':'H','I':'I','L':'I','K':'K','M':'M','F':'F','P':'P','S':'S','T':'S','W':'W','Y':'Y','V':'I'}
    diam = "".join(AA_DIAM[c] for c in seq if c in AA_DIAM)
    for dAA in DIAMONDS: f.append(diam.count(dAA)/max(len(diam),1))
    for a1 in AA20:
        for a2 in AA20:
            f.append((seq.count(a1+a2))/max(L-1,1))
    for d1 in DIAMONDS:
        for d2 in DIAMONDS:
            f.append((diam.count(d1+d2))/max(len(diam)-1,1))
    return f

print("loading hfc + vrc2 + myimm ...", flush=True)
dh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs_h = [str(s) for s in dh["seqs"]]
Yh = dh["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)

dv = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)
seqs_v = [str(s) for s in dv["seqs"]]
Yv = dv["Y"].astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)

dm = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)
seqs_m = [str(s) for s in dm["seqs"]]
Ym = dm["Y"].astype(np.float32)
Bm = (Ym >= np.quantile(Ym, 0.80)).astype(np.float32)

Ev = load_concat(r"C:/EpiPrev/data/vrc2_embeddings/vrc2")
Em = load_concat(r"C:/EpiPrev/data/myimm_embeddings/myimm")

Fv = bio_feat(seqs_v); Fm = bio_feat(seqs_m); Fh = bio_feat(seqs_h)
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)

Xv = np.concatenate([Ev, Fv[:, kb]], 1).astype(np.float32)
Xm = np.concatenate([Em, Fm[:, kb]], 1).astype(np.float32)

rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ti_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
ti_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

# All baselines to run on composition features (21-dim)
def compose_features(seqs):
    """21-dim: 20 AA frequencies + length/50."""
    n=len(seqs); out=np.zeros((n,21)); aa_idx={a:i for i,a in enumerate(AA20)}
    for i,s in enumerate(seqs):
        L=max(len(s),1)
        for c in s:
            if c in aa_idx: out[i,aa_idx[c]]+=1/L
        out[i,20]=L/50
    return out.astype(np.float32)

Xv_comp = compose_features(seqs_v)
Xm_comp = compose_features(seqs_m)

MODEL_DEFS = [
    ("RandomForest",       lambda: RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=42)),
    ("HistGradientBoost",  lambda: HistGradientBoostingClassifier(max_iter=200, random_state=42)),
    ("SVM",                lambda: SVC(kernel='rbf', C=1.0, gamma='scale', probability=True, random_state=42)),
    ("MLP",                lambda: __import__('sklearn.neural_network').neural_network.MLPClassifier(hidden_layer_sizes=(100,50), max_iter=500, random_state=42)),
    ("Logistic",           lambda: LogisticRegression(max_iter=1000, C=1.0, random_state=42)),
    ("kNN",                lambda: KNeighborsClassifier(n_neighbors=15)),
    ("Ridge",              lambda: Ridge(alpha=1.0)),
    ("GaussianNB",         lambda: GaussianNB()),
]

def run_baseline(name, clf, X_calib, y_calib, X_test, y_bin, y_reg, tag):
    clf.fit(X_calib, y_calib)
    if hasattr(clf, 'predict_proba'):
        p = clf.predict_proba(X_test)[:,1]
    elif hasattr(clf, 'decision_function'):
        p = clf.decision_function(X_test)
    else:
        p = clf.predict(X_test)
    auc = float(roc_auc_score(y_bin.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    mcc = float(max(matthews_corrcoef(y_bin.astype(int),(p>=t).astype(int)) for t in ths))
    rho = float(spearmanr(y_reg, p)[0])
    th_y = np.quantile(y_reg, 0.90); y_top = (y_reg >= th_y).astype(int)
    o = np.argsort(-p); k10 = max(int(len(y_reg)*0.10), 1)
    ef = float(y_top[o[:k10]].mean()/max(y_top.mean(), 1e-9))
    print("  %-20s %-20s AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f" % (tag, name, auc, mcc, rho, ef), flush=True)
    return {"AUROC": auc, "MCC": mcc, "rho": rho, "EF@10": ef}

OUT = {}

# ===== VRC2 =====
print("\n=== VRC2 (vrc2_embeddings, P3 protocol) ===", flush=True)
vrc_out = {}
# Embedding-fed HGB baseline
print("  HGB-emb(VRC2)...", flush=True)
vrc_out["HGB-emb"] = run_baseline("HGB-emb",
    HistGradientBoostingClassifier(max_iter=200, random_state=42),
    Xv[ft_idx_v], Bv[ft_idx_v], Xv[ti_idx_v], Bv[ti_idx_v], Yv[ti_idx_v], "VRC2")

for name, make_clf in MODEL_DEFS:
    print("  %s(VRC2)..." % name, flush=True)
    vrc_out[name] = run_baseline(name, make_clf(),
        Xv_comp[ft_idx_v], Bv[ft_idx_v], Xv_comp[ti_idx_v], Bv[ti_idx_v], Yv[ti_idx_v], "VRC2")

# Dolphyn-RF on VRC2
print("  Dolphyn-RF(VRC2)...", flush=True)
Xv_dol = np.array([dolphyn_features(s) for s in seqs_v], dtype=np.float32)
clf = RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=42)
clf.fit(Xv_dol[ft_idx_v], Bv[ft_idx_v])
p = clf.predict_proba(Xv_dol[ti_idx_v])[:,1]
auc = float(roc_auc_score(Bv[ti_idx_v].astype(int), p))
ths = np.quantile(p, np.linspace(0.15,0.85,15))
mcc = float(max(matthews_corrcoef(Bv[ti_idx_v].astype(int),(p>=t).astype(int)) for t in ths))
rho = float(spearmanr(Yv[ti_idx_v], p)[0])
ef = float(((Yv[ti_idx_v]>=np.quantile(Yv[ti_idx_v],0.9)).astype(int))[np.argsort(-p)[:max(int(len(Yv[ti_idx_v])*0.1),1)]].mean()/max(Yv[ti_idx_v].mean(),1e-9))
vrc_out["Dolphyn-RF"] = {"AUROC": auc, "MCC": mcc, "rho": rho, "EF@10": ef}
print("  Dolphyn-RF(VRC2) AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f" % (auc, mcc, rho, ef), flush=True)

OUT["vrc2"] = vrc_out

# ===== MyImm =====
print("\n=== MyImm (myimm_embeddings, P3 protocol) ===", flush=True)
myimm_out = {}
print("  HGB-emb(MyImm)...", flush=True)
myimm_out["HGB-emb"] = run_baseline("HGB-emb",
    HistGradientBoostingClassifier(max_iter=200, random_state=42),
    Xm[ft_idx_m], Bm[ft_idx_m], Xm[ti_idx_m], Bm[ti_idx_m], Ym[ti_idx_m], "MyImm")

for name, make_clf in MODEL_DEFS:
    print("  %s(MyImm)..." % name, flush=True)
    myimm_out[name] = run_baseline(name, make_clf(),
        Xm_comp[ft_idx_m], Bm[ft_idx_m], Xm_comp[ti_idx_m], Bm[ti_idx_m], Ym[ti_idx_m], "MyImm")

# Dolphyn-RF on MyImm
print("  Dolphyn-RF(MyImm)...", flush=True)
Xm_dol = np.array([dolphyn_features(s) for s in seqs_m], dtype=np.float32)
clf = RandomForestClassifier(n_estimators=100, n_jobs=-1, random_state=42)
clf.fit(Xm_dol[ft_idx_m], Bm[ft_idx_m])
p = clf.predict_proba(Xm_dol[ti_idx_m])[:,1]
auc = float(roc_auc_score(Bm[ti_idx_m].astype(int), p))
ths = np.quantile(p, np.linspace(0.15,0.85,15))
mcc = float(max(matthews_corrcoef(Bm[ti_idx_m].astype(int),(p>=t).astype(int)) for t in ths))
rho = float(spearmanr(Ym[ti_idx_m], p)[0])
ef = float(((Ym[ti_idx_m]>=np.quantile(Ym[ti_idx_m],0.9)).astype(int))[np.argsort(-p)[:max(int(len(Ym[ti_idx_m])*0.1),1)]].mean()/max(Ym[ti_idx_m].mean(),1e-9))
myimm_out["Dolphyn-RF"] = {"AUROC": auc, "MCC": mcc, "rho": rho, "EF@10": ef}
print("  Dolphyn-RF(MyImm) AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f" % (auc, mcc, rho, ef), flush=True)

OUT["myimm"] = myimm_out

# Internal benchmark (same as baselines_full internal)
# Already known: EpiCENSUS=0.8615, Dolphyn-RF=0.8295, RF(comp)=0.7997, HGB(comp)=0.7821, HGB-emb=0.8188
# Use existing numbers for internal
print("\nInternal benchmark (from existing results):", flush=True)
OUT["internal"] = {
    "EpiCENSUS":     {"AUROC": 0.8615, "note": "from baselines_full"},
    "Dolphyn-RF":    {"AUROC": 0.8295, "note": "from baseline_dolphyn_rf"},
    "RandomForest":  {"AUROC": 0.7997, "note": "from baselines_vrc2"},
    "HistGradBoost": {"AUROC": 0.7821, "note": "from baselines_vrc2"},
    "HGB-emb":       {"AUROC": 0.8188, "note": "from baselines_vrc2"},
}

json.dump(OUT, open(r"C:/EpiPrev/results/unified_baselines_v2.json","w"), indent=1)
print("\nWROTE unified_baselines_v2.json (%.1f min)" % ((time.time()-t0)/60), flush=True)
