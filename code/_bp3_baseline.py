# -*- coding: utf-8 -*-
"""BepiPred-3.0 (Clifford et al. 2022, DTU; official GitHub UberClifford/BepiPred-3.0)
hard-applied to our task. Faithful pipeline:
  per-residue ESM-2 650M (esm2_t33_650M_UR50D) layer-33 representations
  -> official 5-fold FFNN ensemble (BP3C50IDFFNN, 1280->150->120->45->2, softmax)
  -> per-residue score = mean over 5 folds
  -> peptide score = mean over residues; linear-epitope variant = rolling-mean w9 mean
Zero-shot on ALL three datasets, evaluated on the SAME held-out rows as our model."""
import os, json, time, sys, warnings
import numpy as np
import torch, torch.nn as nn
warnings.filterwarnings("ignore")

sys.path.insert(0, r"C:/EpiPrev/baselines_repo/BepiPred-3.0-main")
from bp3.bepipred3 import MyDenseNet, MODELS_PATH

DEV = torch.device("cuda")
t0 = time.time()
RES_DIR = r"C:/EpiPrev/data/bp3_residue"
os.makedirs(RES_DIR, exist_ok=True)

DATASETS = {
    "hfc":   r"C:/EpiPrev/data/hfc_immunoprev_train.npz",
    "vrc":   r"C:/EpiPrev/data/vrc_immunoprev_train.npz",
    "myimm": r"C:/EpiPrev/data/myimm_sub15k.npz",
}

# ---------- 1. per-residue ESM-2 650M layer-33 extraction (official representation) ----------
# EpiPrev env ships the new `esm` SDK (no legacy esm2 entry point), so load the same
# facebook/esm2_t33_650M_UR50D weights (HF port, local safetensors) via transformers.
from transformers import EsmModel, EsmTokenizer
print("loading esm2_t33_650M_UR50D (HF, local) ...", flush=True)
tok = EsmTokenizer.from_pretrained(r"C:/PLM/models/esm2_650M")
model = EsmModel.from_pretrained(r"C:/PLM/models/esm2_650M")
model.eval().to(DEV)

def extract(ds_name, npz_path):
    out_flat = os.path.join(RES_DIR, ds_name + "_flat.npy")
    out_len  = os.path.join(RES_DIR, ds_name + "_lens.npy")
    if os.path.exists(out_flat):
        print("%s: residue embeddings exist, skip" % ds_name, flush=True); return
    d = np.load(npz_path, allow_pickle=False)
    seqs = [str(s).upper() for s in d["seqs"]]
    data = [("p%06d" % i, s) for i, s in enumerate(seqs)]
    flats, lens = [], []
    B = 128
    for bi in range(0, len(data), B):
        batch_seqs = [s for _, s in data[bi:bi+B]]
        enc = tok(batch_seqs, return_tensors="pt", padding=True, add_special_tokens=True)
        tokens = enc["input_ids"].to(DEV)
        attn = enc["attention_mask"].to(DEV)
        with torch.no_grad():
            out = model(input_ids=tokens, attention_mask=attn, output_hidden_states=True)
        rep = out.last_hidden_state.cpu().numpy()      # (B,Lmax,1280) == fair-esm layer-33 repr
        for i in range(rep.shape[0]):
            ids = tokens[i].cpu().numpy()
            # strip <cls> (index 0) and <eos> (last non-pad token)
            special = tok.all_special_ids
            pos = [j for j, t in enumerate(ids) if int(t) not in set(special)]
            e = rep[i, pos[0]:pos[-1]+1]
            flats.append(e.astype(np.float16)); lens.append(e.shape[0])
        if (bi//B) % 40 == 0:
            print("  %s %d/%d (%.0fs)" % (ds_name, bi, len(data), time.time()-t0), flush=True)
    np.save(out_flat, np.concatenate(flats, 0))
    np.save(out_len, np.array(lens, dtype=np.int64))
    print("%s: extracted %d peptides (%.1f min)" % (ds_name, len(seqs), (time.time()-t0)/60), flush=True)

for name, npz in DATASETS.items():
    extract(name, npz)

# ---------- 2. official 5-fold FFNN ensemble scoring ----------
fold_paths = sorted(MODELS_PATH.glob("BP3C50IDFFNN/*Fold*"))
print("fold models:", [p.name for p in fold_paths], flush=True)
nets = []
for p in fold_paths:
    m = MyDenseNet()
    m.load_state_dict(torch.load(p, map_location=DEV))
    m.eval().to(DEV)
    nets.append(m)
softmax = nn.Softmax(dim=1)

def score_dataset(ds_name):
    flat = np.load(os.path.join(RES_DIR, ds_name + "_flat.npy"))
    lens = np.load(os.path.join(RES_DIR, ds_name + "_lens.npy"))
    d = np.load(DATASETS[ds_name], allow_pickle=False)
    seqs = [str(s).upper() for s in d["seqs"]]
    assert len(seqs) == len(lens)
    raw = np.zeros(len(lens), dtype=np.float32)
    lin = np.zeros(len(lens), dtype=np.float32)
    off = 0
    for i, L in enumerate(lens):
        emb = torch.tensor(flat[off:off+L].astype(np.float32), device=DEV).unsqueeze(0)
        off += L
        with torch.no_grad():
            probs = [softmax(n(emb))[:, 1] for n in nets]
        avg = torch.stack(probs, 1).mean(1).cpu().numpy()
        raw[i] = float(avg.mean())
        lin[i] = float((np.convolve(avg, np.ones(9), 'same')/9.0).mean()) if L >= 9 else raw[i]
        if i % 10000 == 0:
            print("  score %s %d/%d (%.1f min)" % (ds_name, i, len(lens), (time.time()-t0)/60), flush=True)
    return raw, lin

Yh = np.load(DATASETS["hfc"], allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(DATASETS["vrc"], allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(DATASETS["myimm"], allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(int)
Bv = (Yv >= 0.01).astype(int)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(int)
rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False); test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False); test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)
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
    print("%-34s AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f" % (tag, auc, mcc, rho, ef), flush=True)
    return {"tag": tag, "AUROC": auc, "MCC": mcc, "rho": rho, "EF@10": ef}

out = {}
rh, lh = score_dataset("hfc")
out["hfc_raw"] = eval_scores(Bh, Yh, rh, "BP3_hfc(internal,zero-shot)")
out["hfc_lin"] = eval_scores(Bh, Yh, lh, "BP3linear_hfc(internal,zero-shot)")
rv, lv = score_dataset("vrc")
out["vrc_raw"] = eval_scores(Bv[test_idx_v], Yv[test_idx_v], rv[test_idx_v], "BP3_VRC(80%held,zero-shot)")
out["vrc_lin"] = eval_scores(Bv[test_idx_v], Yv[test_idx_v], lv[test_idx_v], "BP3linear_VRC(80%held)")
rm, lm = score_dataset("myimm")
out["myimm_raw"] = eval_scores(Bm[test_idx_m], Ym[test_idx_m], rm[test_idx_m], "BP3_MyImm(80%held,zero-shot)")
out["myimm_lin"] = eval_scores(Bm[test_idx_m], Ym[test_idx_m], lm[test_idx_m], "BP3linear_MyImm(80%held)")

np.savez(r"C:/EpiPrev/results/preds/bp3_scores.npz", hfc=rh, vrc=rv, myimm=rm,
         hfc_lin=lh, vrc_lin=lv, myimm_lin=lm)
json.dump(out, open(r"C:/EpiPrev/results/baseline_bepipred3.json","w"), indent=1)
print("WROTE baseline_bepipred3.json (%.1f min)" % ((time.time()-t0)/60))
