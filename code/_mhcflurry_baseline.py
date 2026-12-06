# -*- coding: utf-8 -*-
"""MHCFlurry 2.0.4 (O'Donnell et al.) hard-applied to long PhIP peptides.
Our peptides exceed the supported 8-15aa length, so we use standard epitope
mapping: all 9-mer windows x HLA supertype panel (A*02:01, A*03:01, B*07:02),
peptide score = max presentation_score over windows x alleles (best-case for
the baseline). Zero-shot on the SAME held-out rows as our model."""
import mhcgnomes
if not hasattr(mhcgnomes, "Class2Pair"):
    mhcgnomes.Class2Pair = mhcgnomes.Pair
import json, time, warnings
import numpy as np
warnings.filterwarnings("ignore")
t0 = time.time()

from mhcflurry import Class1PresentationPredictor
import mhcflurry
print("mhcflurry", mhcflurry.__version__, flush=True)

predictor = Class1PresentationPredictor.load(
    models_dir=r"C:/EpiPrev/baselines_repo/mhf_pres/models")
print("presentation predictor loaded (%.1f min)" % ((time.time()-t0)/60), flush=True)

ALLELES = ["HLA-A*02:01", "HLA-A*03:01", "HLA-B*07:02"]
K = 9
CHUNK = 200000

DATASETS = {
    "hfc":   r"C:/EpiPrev/data/hfc_immunoprev_train.npz",
    "vrc":   r"C:/EpiPrev/data/vrc_immunoprev_train.npz",
    "myimm": r"C:/EpiPrev/data/myimm_sub15k.npz",
}

def peptide_scores(seqs):
    """max over 9-mer windows x alleles of presentation_score."""
    wins, owner = [], []
    for i, s in enumerate(seqs):
        for j in range(0, max(len(s)-K+1, 1)):
            w = s[j:j+K]
            if len(w) == K:
                wins.append(w); owner.append(i)
    owner = np.array(owner)
    best = np.full(len(seqs), -np.inf, dtype=np.float32)
    print("  windows=%d alleles=%d" % (len(wins), len(ALLELES)), flush=True)
    for al in ALLELES:
        preds = []
        for c in range(0, len(wins), CHUNK):
            df = predictor.predict(wins[c:c+CHUNK], [al], verbose=0)
            col = "presentation_score" if "presentation_score" in df.columns else df.columns[-1]
            preds.append(df[col].values.astype(np.float32))
            if (c // CHUNK) % 5 == 0:
                print("    %s %d/%d (%.1f min)" % (al, c, len(wins), (time.time()-t0)/60), flush=True)
        p = np.concatenate(preds)
        # allele-level max per window owner
        best_al = np.full(len(seqs), -np.inf, dtype=np.float32)
        np.maximum.at(best_al, owner, p)
        best = np.maximum(best, best_al)
    return best

from sklearn.metrics import roc_auc_score, matthews_corrcoef
from scipy.stats import spearmanr

def eval_scores(b, y, p, tag):
    auc = float(roc_auc_score(b, p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    mcc = max(float(matthews_corrcoef(b,(p>=t).astype(int))) for t in ths)
    rho = float(spearmanr(y, p)[0])
    th_y = np.quantile(y, 0.90); y_top = (y >= th_y).astype(int)
    o = np.argsort(-p); k10 = max(int(len(y)*0.10),1)
    ef = float(y_top[o[:k10]].mean()/max(y_top.mean(),1e-9))
    print("%-36s AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f" % (tag, auc, mcc, rho, ef), flush=True)
    return {"tag": tag, "AUROC": auc, "MCC": mcc, "rho": rho, "EF@10": ef}

rng = np.random.RandomState(42)
out = {}
all_scores = {}
for name in ["vrc", "myimm", "hfc"]:
    d = np.load(DATASETS[name], allow_pickle=False)
    seqs = [str(s) for s in d["seqs"]]
    Y = d["Y"].astype(np.float32)
    print("%s: scoring %d peptides" % (name, len(seqs)), flush=True)
    sc = peptide_scores(seqs)
    all_scores[name] = sc

def eval_ext(name, Y, q_or_001):
    sc = all_scores[name]
    if q_or_001 == "q80":
        B = (Y >= np.quantile(Y, 0.80)).astype(int)
    else:
        B = (Y >= 0.01).astype(int)
    fi = rng.choice(len(Y), int(0.2*len(Y)), replace=False)
    ti = np.setdiff1d(np.arange(len(Y)), fi)
    return eval_scores(B[ti], Y[ti], sc[ti], "MHCFlurry_%s(80%%held,zero-shot)" % name)

Yh = np.load(DATASETS["hfc"], allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(DATASETS["vrc"], allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(DATASETS["myimm"], allow_pickle=False)["Y"].astype(np.float32)
out["vrc"] = eval_ext("vrc", Yv, "0.01")
out["myimm"] = eval_ext("myimm", Ym, "q80")
out["hfc"] = eval_scores((Yh >= np.quantile(Yh,0.80)).astype(int), Yh, all_scores["hfc"],
                         "MHCFlurry_hfc(internal,zero-shot)")

np.savez(r"C:/EpiPrev/results/preds/mhcflurry_scores.npz",
         hfc=all_scores["hfc"], vrc=all_scores["vrc"], myimm=all_scores["myimm"])
json.dump(out, open(r"C:/EpiPrev/results/baseline_mhcflurry.json","w"), indent=1)
print("WROTE baseline_mhcflurry.json (%.1f min)" % ((time.time()-t0)/60))
