"""EpiCENSUS fusion ladder (rebuild).

Modes: single:<tower> / concat / zca_concat / sag / full /
full_minus_esmc / full_minus_esm3 / logit_stack.

Pinned evaluation probability (H60 clip guardrail, clip BEFORE exp):
    p = 1 / (1 + np.exp(-np.clip(out, -30, 30)))
Training uses raw logits with BCEWithLogitsLoss (clip is eval-path only).

Rebuild landmines honored:
  - learnable temperature via self.log_temp.exp() (never module ref t.exp())
  - trunk head Linear(d,128) -> Linear(128,1) (never Linear(d,1) direct)
  - torch imported locally inside functions/classes (file style)
  - esm3 channel L2-normalized before entering fusion (raw std~253)
  - ZCA whitening: reg-side prerequisite, clf-side poison (reported per task)
"""
import os
import sys
import time
import json
import argparse
import numpy as np

_CODE_DIR = os.path.dirname(os.path.abspath(__file__))
if _CODE_DIR not in sys.path:
    sys.path.insert(0, _CODE_DIR)

import _runtime_guard as rg  # noqa: F401

from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression

VALID_MODES = ("concat", "zca_concat", "sag", "full", "logit_stack")
CLIP_LO, CLIP_HI = -30.0, 30.0


def pinned_prob(out):
    """THE evaluation formula. clip strictly before exp (H60/T2 lesson)."""
    out = np.asarray(out, dtype=float)
    return 1.0 / (1.0 + np.exp(-np.clip(out, CLIP_LO, CLIP_HI)))


def l2norm_rows(X):
    n = np.linalg.norm(X, axis=1, keepdims=True)
    n[n == 0] = 1.0
    return X / n


class ZCA:
    def fit(self, X):
        X = np.asarray(X, dtype=np.float64)
        self.mu_ = X.mean(axis=0)
        Xc = X - self.mu_
        cov = (Xc.T @ Xc) / max(1, len(Xc) - 1)
        eigval, eigvec = np.linalg.eigh(cov)
        self.W_ = eigvec @ np.diag(1.0 / np.sqrt(eigval + 1e-6)) @ eigvec.T
        return self

    def transform(self, X):
        X = np.asarray(X, dtype=np.float64)
        return ((X - self.mu_) @ self.W_).astype(np.float32)


class FusionNet:
    """Trunk Linear(d_in,128)->ReLU->Linear(128,1) with learnable temperature."""

    def __init__(self, d_in, seed):
        from torch import nn
        import torch
        torch.manual_seed(int(seed))
        self.torch = torch
        self.trunk = nn.Sequential(nn.Linear(int(d_in), 128), nn.ReLU(),
                                   nn.Linear(128, 1))
        self.log_temp = nn.Parameter(torch.zeros(1))

    def forward(self, x):
        return self.trunk(x).view(-1) / self.log_temp.exp()

    def fit(self, X, y, task="clf", epochs=40, lr=1e-3, batch=256):
        import torch
        from torch import nn
        Xt = torch.tensor(X, dtype=torch.float32)
        yt = torch.tensor(np.asarray(y, dtype=np.float32))
        opt = torch.optim.Adam(self.parameters(), lr=lr)
        lossf = nn.BCEWithLogitsLoss() if task == "clf" else nn.SmoothL1Loss()
        n = len(Xt)
        self.trunk.train()
        for _ in range(epochs):
            perm = torch.randperm(n)
            for i in range(0, n, batch):
                sel = perm[i:i + batch]
                opt.zero_grad()
                out = self.forward(Xt[sel])
                loss = lossf(out, yt[sel].view(-1))
                loss.backward()
                opt.step()
        self.trunk.eval()

    def parameters(self):
        from torch import nn
        # include log_temp by chaining module params + the raw parameter
        return list(self.trunk.parameters()) + [self.log_temp]

    def raw_out(self, X):
        import torch
        with torch.no_grad():
            out = self.forward(torch.tensor(X, dtype=torch.float32))
        if hasattr(out, "detach"):
            out = out.detach().cpu().numpy()
        return np.asarray(out, dtype=float)


class SagNet:
    """Soft-attention gating: convex combination of per-tower logits."""

    def __init__(self, dims, seed):
        import torch
        from torch import nn
        torch.manual_seed(int(seed))
        self.torch = torch
        self.proj = nn.ModuleList([nn.Sequential(nn.Linear(d, 128), nn.ReLU())
                                   for d in dims])
        self.heads = nn.ModuleList([nn.Linear(128, 1) for _ in dims])
        self.scores = nn.ModuleList([nn.Linear(128, 1) for _ in dims])
        self.log_temp = nn.Parameter(torch.zeros(1))

    def forward(self, xs):
        import torch
        logits, scores = [], []
        for i, x in enumerate(xs):
            h = self.proj[i](x)
            logits.append(self.heads[i](h).view(-1))
            scores.append(self.scores[i](h).view(-1))
        alpha = torch.softmax(torch.stack(scores, dim=1), dim=1)
        logits = torch.stack(logits, dim=1)
        return (alpha * logits).sum(dim=1) / self.log_temp.exp()

    def parameters(self):
        ps = []
        for m in list(self.proj) + list(self.heads) + list(self.scores):
            ps += list(m.parameters())
        return ps + [self.log_temp]

    def fit(self, xs, y, task="clf", epochs=40, lr=1e-3, batch=256):
        import torch
        from torch import nn
        xt = [torch.tensor(x, dtype=torch.float32) for x in xs]
        yt = torch.tensor(np.asarray(y, dtype=np.float32))
        opt = torch.optim.Adam(self.parameters(), lr=lr)
        lossf = nn.BCEWithLogitsLoss() if task == "clf" else nn.SmoothL1Loss()
        n = len(yt)
        for m in self.proj:
            m.train()
        for _ in range(epochs):
            perm = torch.randperm(n)
            for i in range(0, n, batch):
                sel = perm[i:i + batch]
                opt.zero_grad()
                out = self.forward([x[sel] for x in xt])
                loss = lossf(out, yt[sel].view(-1))
                loss.backward()
                opt.step()
        for m in self.proj:
            m.eval()

    def raw_out(self, xs):
        import torch
        with torch.no_grad():
            out = self.forward([torch.tensor(x, dtype=torch.float32) for x in xs])
        if hasattr(out, "detach"):
            out = out.detach().cpu().numpy()
        return np.asarray(out, dtype=float)


class GatedNet:
    """full mode: per-tower projections soft-weight-mixed then trunk."""

    def __init__(self, dims, seed):
        import torch
        from torch import nn
        torch.manual_seed(int(seed))
        self.torch = torch
        self.proj = nn.ModuleList([nn.Sequential(nn.Linear(d, 128), nn.ReLU())
                                   for d in dims])
        self.scores = nn.ModuleList([nn.Linear(128, 1) for _ in dims])
        self.trunk = nn.Sequential(nn.Linear(128, 128), nn.ReLU(),
                                   nn.Linear(128, 1))
        self.log_temp = nn.Parameter(torch.zeros(1))

    def forward(self, xs):
        import torch
        hs, scores = [], []
        for i, x in enumerate(xs):
            h = self.proj[i](x)
            hs.append(h)
            scores.append(self.scores[i](h).view(-1))
        alpha = torch.softmax(torch.stack(scores, dim=1), dim=1).unsqueeze(2)
        H = torch.stack(hs, dim=1)
        mixed = (alpha * H).sum(dim=1)
        return self.trunk(mixed).view(-1) / self.log_temp.exp()

    def parameters(self):
        ps = []
        for m in list(self.proj) + list(self.scores):
            ps += list(m.parameters())
        return ps + list(self.trunk.parameters()) + [self.log_temp]

    def fit(self, xs, y, task="clf", epochs=40, lr=1e-3, batch=256):
        import torch
        from torch import nn
        xt = [torch.tensor(x, dtype=torch.float32) for x in xs]
        yt = torch.tensor(np.asarray(y, dtype=np.float32))
        opt = torch.optim.Adam(self.parameters(), lr=lr)
        lossf = nn.BCEWithLogitsLoss() if task == "clf" else nn.SmoothL1Loss()
        n = len(yt)
        for m in self.proj:
            m.train()
        self.trunk.train()
        for _ in range(epochs):
            perm = torch.randperm(n)
            for i in range(0, n, batch):
                sel = perm[i:i + batch]
                opt.zero_grad()
                out = self.forward([x[sel] for x in xt])
                loss = lossf(out, yt[sel].view(-1))
                loss.backward()
                opt.step()
        for m in self.proj:
            m.eval()
        self.trunk.eval()

    def raw_out(self, xs):
        import torch
        with torch.no_grad():
            out = self.forward([torch.tensor(x, dtype=torch.float32) for x in xs])
        if hasattr(out, "detach"):
            out = out.detach().cpu().numpy()
        return np.asarray(out, dtype=float)


# ---------------- metrics ----------------

def c_index(y, pred):
    y = np.asarray(y, float)
    pred = np.asarray(pred, float)
    num = den = 0.0
    n = len(y)
    for i in range(n):
        for j in range(i + 1, n):
            if y[i] == y[j]:
                continue
            den += 1
            if (y[i] > y[j]) == (pred[i] > pred[j]):
                num += 1
            elif pred[i] == pred[j]:
                num += 0.5
    return num / den if den else float("nan")


def ef_topk(y, pred, frac=0.10):
    y = np.asarray(y, int)
    k = max(1, int(round(len(y) * frac)))
    top = np.argsort(-np.asarray(pred, float))[:k]
    base = y.mean()
    return (y[top].mean() / base) if base > 0 else float("nan")


def clf_metrics(y_true, out):
    p = pinned_prob(out)
    y_true = np.asarray(y_true).astype(int)
    m = {"auroc": float("nan"), "mcc_at_0.5": float("nan")}
    if len(np.unique(y_true)) < 2:
        return m
    m["auroc"] = float(roc_auc_score(y_true, p))
    pred = (p >= 0.5).astype(int)
    tp = int(np.sum((pred == 1) & (y_true == 1)))
    tn = int(np.sum((pred == 0) & (y_true == 0)))
    fp = int(np.sum((pred == 1) & (y_true == 0)))
    fn = int(np.sum((pred == 0) & (y_true == 1)))
    den = np.sqrt(float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    m["mcc_at_0.5"] = 0.0 if den == 0 else float((tp * tn - fp * fn) / den)
    return m


def reg_metrics(y_true, pred, y_bin=None):
    y_true = np.asarray(y_true, float)
    pred = np.asarray(pred, float)
    rho = float(spearmanr(y_true, pred)[0]) if len(y_true) > 2 else float("nan")
    mae = float(np.mean(np.abs(y_true - pred)))
    base = float(np.mean(np.abs(y_true - y_true.mean())))
    rmae = mae / base if base > 0 else float("nan")
    # ef10 is only meaningful against a BINARY ground truth (y2_public);
    # continuous y yields a meaningless ratio -> NaN unless y_bin provided.
    ef10 = float(ef_topk(y_bin, pred, 0.10)) if y_bin is not None else float("nan")
    return {"spearman": rho, "mae": mae, "rmae": rmae,
            "ef10": ef10, "c_index": c_index(y_true, pred)}


# ---------------- data plumbing ----------------

def load_embedding(path):
    """Accept .npy (embeddings) or .npz with emb/ids keys."""
    if path.endswith(".npz"):
        d = np.load(path, allow_pickle=False)
        emb = np.asarray(d["emb"], dtype=np.float32)
        ids = [str(s) for s in d["ids"]] if "ids" in d else None
        return emb, ids
    emb = np.load(path).astype(np.float32)
    return emb, None


def load_labels(path):
    if path.endswith(".npz"):
        d = np.load(path, allow_pickle=False)
        y = np.asarray(d["y"])
        ids = [str(s) for s in d["ids"]] if "ids" in d else None
        return y, ids
    raise ValueError("labels must be npz with y (+ids)")


def row_exists(csv_path, mode, plms_key, seed, tag_col="mode"):
    import csv as _csv
    if not os.path.exists(csv_path):
        return False
    with open(csv_path) as f:
        for row in _csv.DictReader(f):
            if (row.get("mode") == mode and row.get("plms") == plms_key
                    and str(row.get("seed")) == str(seed)):
                return True
    return False


CSV_HEADER = ["ts", "mode", "plms", "task", "seed", "n_train", "n_val",
              "auroc", "mcc_at_0.5", "spearman", "rmae", "ef10", "c_index",
              "fix_note"]


def append_row(csv_path, row):
    import csv as _csv
    exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="") as f:
        w = _csv.writer(f)
        if not exists:
            w.writerow(CSV_HEADER)
        w.writerow([row.get(k, "") for k in CSV_HEADER])


# ---------------- runner ----------------

def run_mode(mode, emb_map, y, ids, seed, plms, task="clf",
             epochs=40, dump_preds=False, preds_dir=None, tag=None,
             y_bin=None):
    """Train/eval one fusion run. Returns (metrics_dict, row_dict)."""
    import numpy as _np
    from baselines import stratified_split
    tr, va = stratified_split(y, seed)
    towers = list(plms)
    plms_key = "+".join(towers)

    if mode.startswith("single:"):
        t = mode.split(":", 1)[1]
        X = emb_map[t]
        if t.startswith("esm3"):
            X = l2norm_rows(X)
        net = FusionNet(X.shape[1], seed)
        net.fit(X[tr], y[tr], task=task, epochs=epochs)
        raw = net.raw_out(X[va])
    elif mode in ("concat", "zca_concat"):
        Xall = np.concatenate(
            [l2norm_rows(emb_map[t]) if t.startswith("esm3") else emb_map[t]
             for t in towers], axis=1)
        if mode == "zca_concat":
            z = ZCA().fit(Xall[tr])
            Xtr, Xva = z.transform(Xall[tr]), z.transform(Xall[va])
        else:
            Xtr, Xva = Xall[tr], Xall[va]
        net = FusionNet(Xtr.shape[1], seed)
        net.fit(Xtr, y[tr], task=task, epochs=epochs)
        raw = net.raw_out(Xva)
    elif mode in ("sag", "full", "full_minus_esmc", "full_minus_esm3"):
        xs_all = [l2norm_rows(emb_map[t]) if t.startswith("esm3") else emb_map[t]
                  for t in towers]
        if mode == "full":
            net = GatedNet([x.shape[1] for x in xs_all], seed)
            net.fit([x[tr] for x in xs_all], y[tr], task=task, epochs=epochs)
            raw = net.raw_out([x[va] for x in xs_all])
        elif mode == "sag":
            net = SagNet([x.shape[1] for x in xs_all], seed)
            net.fit([x[tr] for x in xs_all], y[tr], task=task, epochs=epochs)
            raw = net.raw_out([x[va] for x in xs_all])
        else:  # full_minus_*: gated net on the complement towers
            drop = "esmc_600m" if mode == "full_minus_esmc" else "esm3_sm"
            keep = [i for i, t in enumerate(towers) if t != drop]
            sub = [xs_all[i] for i in keep]
            net = GatedNet([x.shape[1] for x in sub], seed)
            net.fit([x[tr] for x in sub], y[tr], task=task, epochs=epochs)
            raw = net.raw_out([x[va] for x in sub])
    elif mode == "logit_stack":
        # train one single-tower head per tower, stack val logits, LR stacker
        val_logits = []
        for t in towers:
            X = emb_map[t]
            if t.startswith("esm3"):
                X = l2norm_rows(X)
            net = FusionNet(X.shape[1], seed)
            net.fit(X[tr], y[tr], task=task, epochs=epochs)
            val_logits.append(net.raw_out(X[va]))
        S = np.stack(val_logits, axis=1)
        # train-set logits via a second pass on the training portion itself
        tr_logits = []
        for t in towers:
            X = emb_map[t]
            if t.startswith("esm3"):
                X = l2norm_rows(X)
            net = FusionNet(X.shape[1], seed)
            net.fit(X[tr], y[tr], task=task, epochs=epochs)
            tr_logits.append(net.raw_out(X[tr]))
        S_tr = np.stack(tr_logits, axis=1)
        lr = LogisticRegression(C=1.0, max_iter=1000, random_state=int(seed))
        lr.fit(S_tr, np.asarray(y)[tr])
        raw = lr.decision_function(S)
    else:
        raise ValueError("unknown mode: %s" % mode)

    if task == "clf":
        m = clf_metrics(y[va], raw)
    else:
        m = reg_metrics(y[va], raw, y_bin=y_bin)

    row = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "mode": mode,
           "plms": plms_key, "task": task, "seed": seed,
           "n_train": int(len(tr)), "n_val": int(len(va)),
           "auroc": m.get("auroc", ""), "mcc_at_0.5": m.get("mcc_at_0.5", ""),
           "spearman": m.get("spearman", ""), "rmae": m.get("rmae", ""),
           "ef10": m.get("ef10", ""), "c_index": m.get("c_index", ""),
           "fix_note": ""}
    if dump_preds and tag:
        os.makedirs(preds_dir or rg.PREDS_DIR, exist_ok=True)
        p = pinned_prob(raw) if task == "clf" else raw
        import io
        buf = io.BytesIO()
        np.savez(buf, preds=p, y=np.asarray(y)[va],
                 ids=np.array([ids[i] for i in va]), tag=np.array(tag))
        rg.atomic_write_bytes(os.path.join(preds_dir or rg.PREDS_DIR,
                                           tag + ".npz"), buf.getvalue())
    return m, row


FUSION_MODES_CLF_DEFAULT = ("single:esm2_3B", "single:esmc_600m",
                            "single:esm3_sm", "concat", "zca_concat",
                            "sag", "full", "full_minus_esmc",
                            "full_minus_esm3", "logit_stack")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emb", action="append", required=True,
                    help="name=path.npy[.npz], repeatable")
    ap.add_argument("--y", required=True)
    ap.add_argument("--ids", default=None, help="txt ids when emb files are npy")
    ap.add_argument("--mode", required=True)
    ap.add_argument("--plms", default="esm2_3B,esmc_600m,esm3_sm")
    ap.add_argument("--task", default="clf", choices=["clf", "reg"])
    ap.add_argument("--y-bin", default=None,
                    help="npz with binary labels for reg-side ef10")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=40)
    ap.add_argument("--out-csv", default=os.path.join(rg.RESULTS_DIR, "fusion_metrics.csv"))
    ap.add_argument("--dump-preds", action="store_true")
    ap.add_argument("--preds-dir", default=rg.PREDS_DIR)
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()

    emb_map = {}
    for spec in args.emb:
        name, path = spec.split("=", 1)
        emb_map[name], ids_in = load_embedding(path)
        if ids_in:
            emb_map.setdefault("_ids", ids_in)
    ids = emb_map.pop("_ids", None)
    if args.ids:
        with open(args.ids) as f:
            ids = [ln.strip() for ln in f if ln.strip()]
    if ids is None:
        n = len(next(iter(emb_map.values())))
        ids = [str(i) for i in range(n)]
    y, _ = load_labels(args.y)
    plms = [t for t in args.plms.split(",") if t]
    tag = args.tag or ("%s_%s_seed%d" % (args.mode.replace(":", "_"),
                                        args.task, args.seed))
    y_bin = None
    if args.y_bin:
        y_bin, _ = load_labels(args.y_bin)
    m, row = run_mode(args.mode, emb_map, y, ids, args.seed, plms,
                      task=args.task, epochs=args.epochs,
                      dump_preds=args.dump_preds, preds_dir=args.preds_dir,
                      tag=tag, y_bin=y_bin)
    append_row(args.out_csv, row)
    print("[fuse_plm] %s auroc=%s spearman=%s" %
          (tag, row["auroc"], row["spearman"]), flush=True)


if __name__ == "__main__":
    main()
