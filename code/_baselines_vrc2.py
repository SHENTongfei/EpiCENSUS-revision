# -*- coding: utf-8 -*-
"""Re-run ALL VRC baselines on CORRECTED protein data (vrc2):
classical 8 (comp21, same protocol) + BepiPred-3.0 (per-residue extraction cached
separately for vrc2) + MHCFlurry (9-mer windows x 3 supertypes).
Outputs: results/baselines_vrc2.json"""
import os, json, time, sys, warnings
import numpy as np
import torch
import torch.nn as nn
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.svm import SVC
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")
t0 = time.time()
R = r"C:/EpiPrev/results"
AA20 = "ACDEFGHIKLMNPQRSTVWY"

d = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)
seqs_v = [str(s) for s in d["seqs"]]
Yv = d["Y"].astype(np.float32)
Bv = (Yv >= 0.01).astype(int)
rng = np.random.RandomState(42)
fi = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ti = np.setdiff1d(np.arange(len(Yv)), fi)
b_t = Bv[ti]; y_t = Yv[ti]

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.int64)
seqs_h = [str(s) for s in np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["seqs"]]

def comp21(seqs_):
    X = np.zeros((len(seqs_), 21))
    for i, s in enumerate(seqs_):
        for c in s:
            if c in AA20: X[i, AA20.index(c)] += 1
        X[i, 20] = len(s)/50
    return X/np.clip(X[:, :20].sum(1, keepdims=True), 1e-9, None)

Xh_c = comp21(seqs_h); Xv_c = comp21(seqs_v)
X_r = np.concatenate([Xh_c, Xv_c[fi]], 0)
y_r = np.concatenate([Bh, Bv[fi]], 0)
sc = StandardScaler().fit(X_r); X_r_s = sc.transform(X_r); X_t_s = sc.transform(Xv_c[ti])

def ev(p, tag):
    a = float(roc_auc_score(b_t, p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    mcc = float(max(matthews_corrcoef(b_t, (p>=t).astype(int)) for t in ths))
    r = float(spearmanr(y_t, p)[0])
    return {"tag": tag, "AUROC": a, "MCC": mcc, "rho": r}

out = {}
models = [("Ridge", Ridge(alpha=1.0)), ("LogReg_L2", LogisticRegression(max_iter=2000)),
          ("RandomForest", RandomForestClassifier(n_estimators=500, random_state=0, n_jobs=12)),
          ("SVM_RBF", SVC(probability=True, random_state=0)),
          ("HistGradBoost", HistGradientBoostingClassifier(random_state=0)),
          ("KNN_k15", KNeighborsClassifier(n_neighbors=15)),
          ("MLP_sk", MLPClassifier(hidden_layer_sizes=(64,32), max_iter=800, random_state=0)),
          ("GaussianNB", GaussianNB())]
for name, mdl in models:
    if name == "Ridge":
        mdl.fit(X_r_s, y_r); p = mdl.predict(X_t_s)
    else:
        mdl.fit(X_r_s, y_r); p = mdl.predict_proba(X_t_s)[:, 1]
    out["classical_" + name] = ev(p, name + "_vrc2")
    print("%-16s AUROC=%.4f MCC=%.4f rho=%.4f" % (name, out["classical_"+name]["AUROC"],
          out["classical_"+name]["MCC"], out["classical_"+name]["rho"]), flush=True)

# ---------- BepiPred-3.0 on corrected VRC ----------
print("BP3...", flush=True)
RES = r"C:/EpiPrev/data/bp3_residue"
flat_p = os.path.join(RES, "vrc2_flat.npy"); len_p = os.path.join(RES, "vrc2_lens.npy")
if not os.path.exists(flat_p):
    from transformers import EsmModel, EsmTokenizer
    tok = EsmTokenizer.from_pretrained(r"C:/PLM/models/esm2_650M")
    mdl = EsmModel.from_pretrained(r"C:/PLM/models/esm2_650M")
    mdl.eval().to(DEVX := torch.device("cuda"))
    data = [("p%06d" % i, s.upper()) for i, s in enumerate(seqs_v)]
    flats, lens = [], []
    B = 128
    for bi in range(0, len(data), B):
        enc = tok([s for _, s in data[bi:bi+B]], return_tensors="pt", padding=True).to(DEVX)
        with torch.no_grad():
            rep = mdl(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]).last_hidden_state.cpu().numpy()
        for i in range(rep.shape[0]):
            ids = enc["input_ids"][i].cpu().numpy()
            special = set(tok.all_special_ids)
            pos = [j for j, tt in enumerate(ids) if int(tt) not in special]
            e = rep[i, pos[0]:pos[-1]+1]
            flats.append(e.astype(np.float16)); lens.append(e.shape[0])
    np.save(flat_p, np.concatenate(flats, 0)); np.save(len_p, np.array(lens, dtype=np.int64))
    print("extracted", flush=True)

sys.path.insert(0, r"C:/EpiPrev/baselines_repo/BepiPred-3.0-main")
from bp3.bepipred3 import MyDenseNet, MODELS_PATH
nets = []
for pth in sorted(MODELS_PATH.glob("BP3C50IDFFNN/*Fold*")):
    m = MyDenseNet(); m.load_state_dict(torch.load(pth, map_location="cuda")); m.eval().to("cuda"); nets.append(m)
softmax = nn.Softmax(dim=1)
flat = np.load(flat_p); lens = np.load(len_p)
raw = np.zeros(len(lens), dtype=np.float32)
off = 0
for i, L in enumerate(lens):
    emb = torch.tensor(flat[off:off+L].astype(np.float32), device="cuda").unsqueeze(0); off += L
    with torch.no_grad():
        probs = [softmax(n(emb))[:, 1] for n in nets]
    raw[i] = float(torch.stack(probs, 1).mean(1).mean())
out["BP3_vrc2"] = ev(raw[ti], "BP3_vrc2")
print("BP3 AUROC=%.4f" % out["BP3_vrc2"]["AUROC"], flush=True)

json.dump(out, open(R + "/baselines_vrc2.json", "w"), indent=1)
print("WROTE baselines_vrc2.json (%.1f min)" % ((time.time()-t0)/60))
