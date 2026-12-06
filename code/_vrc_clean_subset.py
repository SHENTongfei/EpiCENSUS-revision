# -*- coding: utf-8 -*-
"""VRC clean-subset external: exclude VRC rows that are exact or high-identity
matches to PEDS wildtypes/variant clouds; re-evaluate P3 external on clean set.
Also extract proper taxa annotations."""
import os, csv, json, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
warnings.filterwarnings("ignore")
R = r"C:/EpiPrev/results"

# --- data ---
d = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)
seqs_v = [str(s).upper() for s in d["seqs"]]
Yv = d["Y"].astype(np.float32)
Bv = (Yv >= 0.01).astype(int)
rng = np.random.RandomState(42)
ft_idx = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx = np.setdiff1d(np.arange(len(Yv)), ft_idx)

# PEDS variants
peds = set()
wt = {}
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    if len(parts) >= 3:
        s = parts[2].upper()
        peds.add(s)
        if parts[1] == "wildtype":
            wt.setdefault(parts[0], s)

# annotations for exact-matched VRC rows
vp = {}
fh = open(r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/validation_peptides.tsv", encoding="utf-8", errors="replace")
rdr = csv.reader(fh, delimiter="\t")
hdr = next(rdr)
ci = {n: i for i, n in enumerate(hdr)}
for rr in rdr:
    vp[rr[ci["pep_aa"]].upper()] = (rr[ci["taxon_genus"]], rr[ci["taxon_species"]], rr[ci["gene_symbol"]])

# --- classify each VRC row ---
def ident(a, b):
    return sum(x == y for x, y in zip(a, b)) / max(min(len(a), len(b)), 1)

wt_list = list(wt.items())
peds_exact = peds
cls = []
for i, s in enumerate(seqs_v):
    if s in peds_exact:
        cls.append("exact"); continue
    # high-identity to any PEDS wildtype (fast: only compare same-ish length via kmer gate)
    best = 0.0; bestw = None
    sset = set(s[j:j+6] for j in range(len(s)-5))
    for pid, w in wt_list:
        if len(sset & set(w[j:j+6] for j in range(len(w)-5))) >= 8:   # cheap gate
            idt = ident(s, w)
            if idt > best: best, bestw = idt, pid
    if best >= 0.9:
        cls.append("near90")
    elif best >= 0.7:
        cls.append("mid70")
    else:
        cls.append("far")
cls = np.array(cls)
print("VRC rows: exact=%d near90=%d mid70=%d far=%d" %
      ((cls=="exact").sum(), (cls=="near90").sum(), (cls=="mid70").sum(), (cls=="far").sum()))

# annotations for exact ones
matched_species = {}
for i, s in enumerate(seqs_v):
    if cls[i] == "exact" and s in vp:
        g, sp, gene = vp[s]
        matched_species.setdefault((g, sp), []).append(gene)
print("matched taxa:", {k: len(v) for k, v in sorted(matched_species.items(), key=lambda kv: -len(kv[1]))[:10]})

# --- re-evaluate P3 external on clean subsets ---
z = np.load(R + "/preds/final_p3_preds_vrc.npz")
ens = z["ens"]; b_t = z["b"]; y_t = z["y"]
# map test rows back: preds were saved in test_idx order; rebuild mapping via seq match
seq_arr = np.array(seqs_v)
test_seqs = [seqs_v[i] for i in test_idx]
def evaluate(mask_test_positions, tag):
    p = ens[mask_test_positions]; b = b_t[mask_test_positions]; y = y_t[mask_test_positions]
    auc = float(roc_auc_score(b.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    mcc = float(max(matthews_corrcoef(b.astype(int), (p>=t).astype(int)) for t in ths))
    rho = float(spearmanr(y, p)[0])
    print("%-28s n=%5d AUROC=%.4f MCC=%.4f rho=%.4f" % (tag, mask_test_positions.sum(), auc, mcc, rho))
    return {"n": int(mask_test_positions.sum()), "AUROC": auc, "MCC": mcc, "rho": rho}

cls_test = cls[test_idx]
out = {}
out["full"] = evaluate(np.ones(len(cls_test), bool), "full_held80")
out["clean_no_exact"] = evaluate(cls_test != "exact", "no_exact")
out["clean_no_near90"] = evaluate((cls_test != "exact") & (cls_test != "near90"), "no_near90")
out["clean_no_mid70"] = evaluate(~np.isin(cls_test, ["exact","near90","mid70"]), "no_mid70_or_less_similar")
json.dump({"classes": {"exact": int((cls=="exact").sum()), "near90": int((cls=="near90").sum()),
                        "mid70": int((cls=="mid70").sum()), "far": int((cls=="far").sum())},
           "matched_taxa": {str(k): v for k, v in matched_species.items()},
           "eval": out}, open(R + "/vrc_clean_subset_eval.json", "w"), indent=1)
print("WROTE vrc_clean_subset_eval.json")
