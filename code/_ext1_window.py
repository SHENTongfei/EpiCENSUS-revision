# -*- coding: utf-8 -*-
"""Window-aggregation external VRC: apply the 15-mer internal ankh model at
native 15-mer granularity. For each VRC 50-mer, embed all 15-mer sub-windows
with ankh, score each with the frozen 15-mer model, aggregate (max/mean).
Compare AUROC vs Dolphyn published 0.581. Needs VRC 15-mer window embeddings."""
import os, json, csv
import numpy as np
from scipy.special import expit
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn

SPL = r"C:/EpiPrev/data/splits"; ROW = r"C:/EpiPrev/data/row_embeddings"
VRC_CSV = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/VRC_reactivity_validation.csv"
VRC_IDS = r"C:/EpiPrev/data/external/vrc7k/vrc7k_ids.txt"
DPROB = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/validation_peptide_probabilities.json"

# internal 15-mer model (trained on balanced PEDS ankh)
def load_split(name):
    with open(os.path.join(SPL, name + ".csv")) as f: rows = list(csv.DictReader(f))
    return [r["id"] for r in rows], np.array([int(float(r["y"])) for r in rows])
bal_ids, bal_y = load_split("train_balanced")
AX, ids_a = (lambda d: (np.asarray(d["X"], dtype=np.float32), [str(s) for s in d["ids"]]))(np.load(os.path.join(ROW, "ankh_base.npz"), allow_pickle=False))
idx = {rid: i for i, rid in enumerate(ids_a)}
AXtr = AX[[idx[i] for i in bal_ids]]
def train_head(Xtr, seed, h=128, lr=5e-4, epochs=200):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(Xtr.shape[1], h), nn.ReLU(), nn.Dropout(0.2), nn.Linear(h, 1))
    opt = torch.optim.Adam(net.parameters(), lr=lr, weight_decay=1e-5)
    Xt = torch.tensor(Xtr); yt = torch.tensor(bal_y.astype(int), dtype=torch.float32).view(-1,1)
    L = nn.BCEWithLogitsLoss()
    for _ in range(epochs): opt.zero_grad(); L(net(Xt), yt).backward(); opt.step()
    return net
def score(net, X):
    net.eval()
    with torch.no_grad(): return expit(net(torch.tensor(np.asarray(X,dtype=np.float32))).numpy().ravel())
nets = [train_head(AXtr, s) for s in range(5)]
print("frozen 15-mer internal model ready")

# VRC peptides (50-mer) + labels
rows = list(csv.DictReader(open(VRC_CSV, encoding="utf-8")))
peps = [r["u_pep_id"].split("_", 2)[-1] for r in rows]
vlab = np.array([int(float(r["min 1 sample reactive"])) for r in rows])
# 15-mer windows per peptide
W = 15
windows = []   # list of (peptide_idx, win_seq)
for pi, p in enumerate(peps):
    for s in range(len(p) - W + 1):
        windows.append((pi, p[s:s+W]))
print("VRC peptides=%d  15-mer windows=%d" % (len(peps), len(windows)))

# embed windows with ankh via EB? Need a fasta + EB. Instead here we build fasta
# and invoke EB GPU. But to keep this self-contained, we assume a windows fasta
# and embeddings already produced at data/external/vrc7k/embeddings/windows15/.
WF = r"C:/EpiPrev/data/external/vrc7k/vrc7k_windows15.fasta"
WN = r"C:/EpiPrev/data/external/vrc7k/embeddings/windows15/ankh_base/embeddings.npz"
if not os.path.exists(WN):
    # build windows fasta
    with open(WF, "w", encoding="utf-8") as f:
        for k, (pi, ws) in enumerate(windows):
            f.write(">w%d_%d\n%s\n" % (k, pi, ws))
    print("windows fasta written, rows=", len(windows), "-> now need EB embed at", WN)
    raise SystemExit("run EB to embed windows fasta first")

wemb = np.asarray(np.load(WN, allow_pickle=False)["arr"], dtype=np.float32)
print("window emb shape=", wemb.shape)
# aggregate per peptide: max/mean of window scores
wscore = np.mean([score(n, wemb) for n in nets], 0)
pep_score_max = np.zeros(len(peps)); pep_score_mean = np.zeros(len(peps))
cnt = np.zeros(len(peps), int)
for k, (pi, ws) in enumerate(windows):
    pep_score_max[pi] = max(pep_score_max[pi], wscore[k])
    pep_score_mean[pi] += wscore[k]; cnt[pi] += 1
pep_score_mean = pep_score_mean / np.clip(cnt, 1, None)

# compare
for name, s in [("window_max", pep_score_max), ("window_mean", pep_score_mean)]:
    auc = roc_auc_score(vlab, s)
    print("%-14s VRC AUROC=%.4f" % (name, auc))
dp = json.load(open(DPROB, encoding="utf-8"))
uid_order = [r["u_pep_id"] for r in rows]
dp_s = np.array([np.mean(dp[u]) if u in dp else np.nan for u in uid_order])
mask = ~np.isnan(dp_s)
print("Dolphyn published VRC AUROC=%.4f" % roc_auc_score(vlab[mask], dp_s[mask]))
res = {"vrc_peptides": len(peps), "windows": len(windows),
       "window_max_auroc": float(roc_auc_score(vlab, pep_score_max)),
       "window_mean_auroc": float(roc_auc_score(vlab, pep_score_mean)),
       "dolphyn_published": float(roc_auc_score(vlab[mask], dp_s[mask]))}
json.dump(res, open(r"C:/EpiPrev/results/ext1_vrc_window.json", "w"), ensure_ascii=False, indent=2)
print("WROTE")