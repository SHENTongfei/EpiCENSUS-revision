# -*- coding: utf-8 -*-
"""Figure-layer gap fill: dump per-sample predictions that figures need.
A1. internal final hybrid blend OOF (offline from saved components) -> internal_final_blend_oof.npz
A2. vrc2 per-sample baselines (Ridge/LogReg/RF/HGB comp21 + BP3 from cached residue emb)
    -> vrc2_baseline_preds.npz
A3. myimm per-sample baselines (same 4 fast classical; protocol = _baselines_sklearn.py)
    -> myimm_baseline_preds.npz
Reproduced AUROCs are asserted against published JSON (tol 2e-3)."""
import json, time, warnings
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import Ridge, LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore")
t0 = time.time()
R = r"C:/EpiPrev/results"
AA = "ACDEFGHIKLMNPQRSTVWY"

# ---------- A1 internal blend OOF ----------
oof_mlp = np.load(R + "/preds/internal_final_oof.npz")["oof_mlp"]
zg = np.load(R + "/preds/internal_grouped_oof.npz")
oof_blend = 0.7*oof_mlp + 0.15*zg["oof_hgb"] + 0.15*zg["oof_drf"]
Y = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
B = (Y >= np.quantile(Y, 0.80)).astype(np.int64)
auc_blend = roc_auc_score(B, oof_blend)
pub = json.load(open(R + "/internal_FINAL.json"))["best_metrics"]["AUROC"]
print("internal blend AUROC=%.4f (published %.4f)" % (auc_blend, pub), flush=True)
assert abs(auc_blend - pub) < 2e-3, "blend mismatch"
np.savez(R + "/preds/internal_final_blend_oof.npz", oof_blend=oof_blend.astype(np.float32))
print("A1 done (%.1f min)" % ((time.time()-t0)/60), flush=True)

# ---------- shared loaders ----------
HFC = r"C:/EpiPrev/data/hfc_immunoprev_train.npz"
def comp_npz(p):
    d = np.load(p, allow_pickle=False); ss = [str(s) for s in d["seqs"]]
    return comp_seqs(ss)
def comp_seqs(ss):
    X = np.zeros((len(ss), 21))
    for i, s in enumerate(ss):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s)/50
    return X/np.clip(X[:, :20].sum(1, keepdims=True), 1e-9, None)
Yh = np.load(HFC, allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
Xh_c = comp_npz(HFC)

def run4(name_prefix, X_c, B_c, Y_c, fi, ti, pub_key, pub_file, store):
    X_fi = X_c[fi]
    X_r = np.concatenate([Xh_c, X_fi], 0)
    y_r = np.concatenate([Bh, B_c[fi]], 0)
    sc = StandardScaler().fit(X_r); X_r_s = sc.transform(X_r); X_t_s = sc.transform(X_c[ti])
    for name, mdl in [("Ridge", Ridge(alpha=1.0)), ("LogReg_L2", LogisticRegression(max_iter=2000)),
                      ("RandomForest", RandomForestClassifier(n_estimators=500, random_state=0, n_jobs=12)),
                      ("HistGradBoost", HistGradientBoostingClassifier(random_state=0))]:
        mdl.fit(X_r_s, y_r)
        p = mdl.predict(X_t_s) if name == "Ridge" else mdl.predict_proba(X_t_s)[:, 1]
        auc = roc_auc_score(B_c[ti].astype(int), p)
        store[name] = p.astype(np.float32)
        print("%s %-14s AUROC=%.4f (%.1f min)" % (name_prefix, name, auc, (time.time()-t0)/60), flush=True)
        if name == pub_key:
            ref = json.load(open(R + "/" + pub_file))
            if isinstance(ref, dict):
                k = [k0 for k0 in ref if pub_key in k0][0]; pub_auc = ref[k]["AUROC"]
            else:  # list of {"tag": ...}
                hits = [r0 for r0 in ref if name_prefix in r0["tag"] and pub_key in r0["tag"]]
                pub_auc = hits[0]["AUROC"]
            print("   published ref=%.4f" % pub_auc, flush=True)
            assert abs(auc - pub_auc) < 2e-3, "%s %s mismatch" % (name_prefix, name)

# ---------- A2 vrc2 ----------
dv = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)
seqs_v = [str(s) for s in dv["seqs"]]
Yv = dv["Y"].astype(np.float32); Bv = (Yv >= 0.01).astype(int)
rng = np.random.RandomState(42)
fi_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ti_v = np.setdiff1d(np.arange(len(Yv)), fi_v)
store_v = {"b": Bv[ti_v].astype(np.float32), "y": Yv[ti_v]}
run4("vrc2", comp_seqs(seqs_v), Bv, Yv, fi_v, ti_v, "RandomForest", "baselines_vrc2.json", store_v)

# BP3 per-sample from cached residue embeddings (vrc2)
import torch, torch.nn as nn
sys_path = r"C:/EpiPrev/baselines_repo/BepiPred-3.0-main"
import sys
sys.path.insert(0, sys_path)
from bp3.bepipred3 import MyDenseNet, MODELS_PATH
nets = []
for pth in sorted(MODELS_PATH.glob("BP3C50IDFFNN/*Fold*")):
    m = MyDenseNet(); m.load_state_dict(torch.load(pth, map_location="cuda")); m.eval().to("cuda"); nets.append(m)
softmax = nn.Softmax(dim=1)
flat = np.load(r"C:/EpiPrev/data/bp3_residue/vrc2_flat.npy")
lens = np.load(r"C:/EpiPrev/data/bp3_residue/vrc2_lens.npy")
raw = np.zeros(len(lens), dtype=np.float32); off = 0
for i, L in enumerate(lens):
    emb = torch.tensor(flat[off:off+L].astype(np.float32), device="cuda").unsqueeze(0); off += L
    with torch.no_grad():
        probs = [softmax(n(emb))[:, 1] for n in nets]
    raw[i] = float(torch.stack(probs, 1).mean(1).mean())
store_v["BP3"] = raw[ti_v]
auc_bp3 = roc_auc_score(Bv[ti_v], raw[ti_v])
ref = json.load(open(R + "/baselines_vrc2.json"))["BP3_vrc2"]["AUROC"]
print("vrc2 BP3 AUROC=%.4f (published %.4f)" % (auc_bp3, ref), flush=True)
assert abs(auc_bp3 - ref) < 2e-3, "BP3 mismatch"
np.savez(R + "/preds/vrc2_baseline_preds.npz", **store_v)
print("A2 done (%.1f min)" % ((time.time()-t0)/60), flush=True)

# ---------- A3 myimm ----------
dm = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)
seqs_m = [str(s) for s in dm["seqs"]]
Ym = dm["Y"].astype(np.float32); Bm = (Ym >= np.quantile(Ym, 0.80)).astype(np.float32)
fi_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)  # fresh rng42 stream, same as original script order
ti_m = np.setdiff1d(np.arange(len(Ym)), fi_m)
store_m = {"b": Bm[ti_m].astype(np.float32), "y": Ym[ti_m]}
run4("myimm", comp_seqs(seqs_m), Bm, Ym, fi_m, ti_m, "RandomForest", "baselines_sklearn.json", store_m)
np.savez(R + "/preds/myimm_baseline_preds.npz", **store_m)
print("A3 done (%.1f min)" % ((time.time()-t0)/60), flush=True)
print("ALL GAPFILL DONE")
