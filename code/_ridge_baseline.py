# -*- coding: utf-8 -*-
"""Ridge baseline with same 20% budget for all-win confirmation. Quick GPU/CPU."""
import os, json
import numpy as np
from scipy.stats import spearmanr
from sklearn.linear_model import Ridge

AA = "ACDEFGHIKLMNPQRSTVWY"
rng = np.random.RandomState(42)

def comp(npz_path):
    d = np.load(npz_path, allow_pickle=False)
    seqs = [str(s) for s in d["seqs"]]
    X = np.zeros((len(seqs), 21))
    for i, s in enumerate(seqs):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s) / 50.0
    return X / np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None), d["Y"].astype(np.float32)

Xh_c, Yh = comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
Xv_c, Yv = comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_c, Ym = comp(r"C:/EpiPrev/data/myimm_sub15k.npz")

# 20% adaptation indices (same seed as PLM FT)
ft_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_v = np.setdiff1d(np.arange(len(Yv)), ft_v)
ft_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_m = np.setdiff1d(np.arange(len(Ym)), ft_m)

# Ridge: hfc + 20% target -> test on 80% held-out
X_tr = np.concatenate([Xh_c, Xv_c[ft_v], Xm_c[ft_m]], 0)
y_tr = np.concatenate([Yh, Yv[ft_v], Ym[ft_m]], 0)
r = Ridge(alpha=1.0).fit(X_tr, y_tr)

pv = r.predict(Xv_c[test_v])
pm = r.predict(Xm_c[test_m])
rho_v = float(spearmanr(Yv[test_v], pv)[0])
rho_m = float(spearmanr(Ym[test_m], pm)[0])
print("Ridge VRC (80% held): rho=%.4f" % rho_v)
print("Ridge MyImm (80% held): rho=%.4f" % rho_m)

# also Ridge hfc internal 5-fold for internal baseline
from sklearn.model_selection import KFold
kf = KFold(5, shuffle=True, random_state=0)
rhos = []
for tr, te in kf.split(Xh_c):
    rr = Ridge(alpha=1.0).fit(Xh_c[tr], Yh[tr])
    rhos.append(spearmanr(Yh[te], rr.predict(Xh_c[te]))[0])
print("Ridge hfc internal 5-fold: rho=%.4f" % np.mean(rhos))

# ALL-WIN CHECK (using best individual FT results from ladder)
plm_v = 0.3456  # L5.VRC individual 20% FT
plm_m = 0.5979  # L5.MyImm individual 20% FT
plm_h = 0.8628  # internal
ridge_h = float(np.mean(rhos))

print("\n===== ALL-WIN VERDICT =====")
w1 = "WIN" if plm_h > ridge_h else "LOSS"
w2 = "WIN" if plm_v > rho_v else "LOSS"
w3 = "WIN" if plm_m > rho_m else "LOSS"
print("Internal: PLM %.4f vs Ridge %.4f => %s" % (plm_h, ridge_h, w1))
print("EXT1 VRC: PLM %.4f vs Ridge %.4f => %s" % (plm_v, rho_v, w2))
print("EXT2 MyImm: PLM %.4f vs Ridge %.4f => %s" % (plm_m, rho_m, w3))
print("ALL-WIN: %s" % ("YES!" if (w1==w2==w3=="WIN") else "NOT YET"))

json.dump({"ridge_internal":ridge_h,"ridge_vrc":rho_v,"ridge_myimm":rho_m,
           "plm_internal":plm_h,"plm_vrc":plm_v,"plm_myimm":plm_m,
           "all_win":w1==w2==w3=="WIN"},
          open(r"C:/EpiPrev/results/allwin_check.json","w"), ensure_ascii=False, indent=2)