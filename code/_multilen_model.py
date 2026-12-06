# -*- coding: utf-8 -*-
"""Mixed-length length-robust model: train on PEDS 15-45mer ankh embeddings
(+ length feature), evaluate internal CV + external VRC 50-mer transfer.
Goal: external VRC AUROC > Dolphyn published 0.581 (was 0.539 with 15-mer-only).
Labels aggregated across lengths (50.7% pos). Internal data only (compliant)."""
import os, json, re, csv
import numpy as np
from scipy.special import expit
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import StratifiedKFold
import torch, torch.nn as nn

ML_EMB = r"C:/EpiPrev/data/peds_15mer/multilen_embeddings/multilen/ankh_base/embeddings.npz"
ML_LAB = r"C:/EpiPrev/data/processed/multilen_labels.npy"
ML_IDS = r"C:/EpiPrev/data/processed/multilen_ids.txt"
VRC_EMB = r"C:/EpiPrev/data/external/vrc7k/embeddings/vrc/ankh_base/embeddings.npz"
VRC_LAB = r"C:/EpiPrev/data/external/vrc7k/vrc7k_labels.npy"
DPROB = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/validation_peptide_probabilities.json"
VRC_CSV = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/VRC_reactivity_validation.csv"
OUT = r"C:/EpiPrev/results/multilen_model_vrc.json"

X = np.asarray(np.load(ML_EMB, allow_pickle=False)["arr"], dtype=np.float32)
y = np.load(ML_LAB)
ids = [l.strip() for l in open(ML_IDS, encoding="utf-8") if l.strip()]
# length from id ml{L}_{i}_{L}
L = np.array([int(re.match(r"ml(\d+)_", i).group(1)) for i in ids], dtype=np.float32)
Lnorm = (L - 15.0) / 30.0  # 15..45 -> 0..1
print("multilen X=%s y_pos=%.3f len_range=%d-%d" % (X.shape, y.mean(), int(L.min()), int(L.max())))

VX = np.asarray(np.load(VRC_EMB, allow_pickle=False)["arr"], dtype=np.float32)
VL = np.load(VRC_LAB)
print("VRC X=%s y_pos=%.3f" % (VX.shape, VL.mean()))

def build_feats(F, LN, use_len):
    if use_len:
        return np.concatenate([F, LN.reshape(-1, 1)], 1).astype(np.float32)
    return F

def train(Ftr, ytr, seed, use_len, epochs=150, h=128, lr=5e-4, wd=1e-5, dr=0.2):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Ftr.shape[1], h), nn.ReLU(), nn.Dropout(dr), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=wd)
    Xt = torch.tensor(Ftr); yt = torch.tensor(ytr, dtype=torch.float32).view(-1, 1)
    Lf = nn.BCEWithLogitsLoss()
    for _ in range(epochs): opt.zero_grad(); Lf(net(Xt), yt).backward(); opt.step()
    return net
def pred(net, F):
    net.eval()
    with torch.no_grad(): return expit(net(torch.tensor(F)).numpy().ravel())

res = {}
for use_len in [False, True]:
    # internal 5-fold CV (stratified)
    skf = StratifiedKFold(5, shuffle=True, random_state=0)
    aucs_in = []
    nets = []
    F = build_feats(X, Lnorm, use_len)
    for tr, va in skf.split(F, y):
        n = train(F[tr], y[tr], 0, use_len)
        nets.append(n)
        aucs_in.append(roc_auc_score(y[va], pred(n, F[va])))
    # VRC external: normalized length of 50-mer = (50-15)/30 = 1.1667
    Fv = build_feats(VX, np.full(len(VX), (50-15)/30.0), use_len)
    sv = np.mean([pred(n, Fv) for n in nets], 0)
    auc_vrc = roc_auc_score(VL, sv)
    key = "lenfeat" if use_len else "no_lenfeat"
    res[key] = {"internal_cv_auroc": float(np.mean(aucs_in)), "internal_std": float(np.std(aucs_in)),
                "vrc_auroc": float(auc_vrc), "vrc_mcc": float(matthews_corrcoef(VL, (sv>=0.5).astype(int)))}
    print("%-10s internal=%.4f±%.4f  VRC=%.4f" % (key, np.mean(aucs_in), np.std(aucs_in), auc_vrc))

# Dolphyn published VRC baseline
dp = json.load(open(DPROB, encoding="utf-8"))
rows = list(csv.DictReader(open(VRC_CSV, encoding="utf-8")))
uid_order = [r["u_pep_id"] for r in rows]
dp_s = np.array([np.mean(dp[uid]) if uid in dp else np.nan for uid in uid_order])
mask = ~np.isnan(dp_s)
res["dolphyn_published_vrc_auroc"] = float(roc_auc_score(VL[mask], dp_s[mask]))
print("Dolphyn published VRC AUROC=%.4f" % res["dolphyn_published_vrc_auroc"])

json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("WROTE", OUT)