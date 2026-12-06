"""EpiCENSUS baselines: B0 (RF + handcrafted features) and B2/B3 (PLM
embedding MLPs) with the shared deterministic stratified splitter.

Head structure is FIXED (rebuild landmine): Linear(d_in,128) -> ReLU ->
Linear(128,1).  Never Linear(d,1) direct head.

Evaluation uses a bare stable sigmoid (scipy expit) -- the B3 clf crown
number 0.8232 was produced with an unguarded sigmoid here; the
clip-before-exp guardrail belongs to fuse_plm.py evaluation only.

Anchors (REBUILD_SPEC 4):
  peds_rf  test auroc 0.6873±0.0185   (Dolphin RF parity Test/OOB/Whole
           0.6760/0.7686/0.9914 vs paper 0.6726/0.7624/0.9924, d<=0.02)
  peds_mlp 0.6280±0.0029
"""
import os
import sys
import json
import time
import argparse
import numpy as np

_CODE_DIR = os.path.dirname(os.path.abspath(__file__))
if _CODE_DIR not in sys.path:
    sys.path.insert(0, _CODE_DIR)

import _runtime_guard as rg  # noqa: F401  (env guard side effects)

from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

SEEDS_DEFAULT = (0, 1, 2, 3, 4)


def stratified_split(y, seed, val_frac=0.2):
    """Deterministic split with numpy RandomState(seed).

    Binary/multiclass labels: per-class shuffle (same-source splitter used by
    y2_calibration and the trigger chain, historically baselines.py:207).
    Continuous targets: stratify by 10 quantile bins so both arms keep the
    target distribution (otherwise every unique value is its own class and
    the val set collapses to empty).  Returns (train_idx, val_idx) sorted.
    """
    y = np.asarray(y)
    rng = np.random.RandomState(int(seed))
    y_key = y
    if len(np.unique(y)) > 20:  # continuous target -> quantile-bin stratify
        qs = np.quantile(y, np.linspace(0, 1, 11)[1:-1])
        y_key = np.searchsorted(qs, y, side="right")
    train_parts, val_parts = [], []
    for cls in np.unique(y_key):
        idx = np.where(y_key == cls)[0]
        perm = rng.permutation(idx)
        n_val = int(round(len(idx) * val_frac))
        val_parts.append(perm[:n_val])
        train_parts.append(perm[n_val:])
    train_idx = np.sort(np.concatenate(train_parts)) if train_parts else np.array([], int)
    val_idx = np.sort(np.concatenate(val_parts)) if val_parts else np.array([], int)
    return train_idx, val_idx


def clf_metrics(y_true, score):
    y_true = np.asarray(y_true).astype(int)
    score = np.asarray(score, dtype=float)
    out = {"auroc": float("nan"), "mcc_at_0.5": float("nan")}
    if len(np.unique(y_true)) < 2:
        return out
    out["auroc"] = float(roc_auc_score(y_true, score))
    pred = (score >= 0.5).astype(int)
    tp = int(np.sum((pred == 1) & (y_true == 1)))
    tn = int(np.sum((pred == 0) & (y_true == 0)))
    fp = int(np.sum((pred == 1) & (y_true == 0)))
    fn = int(np.sum((pred == 0) & (y_true == 1)))
    denom = np.sqrt(float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    out["mcc_at_0.5"] = 0.0 if denom == 0 else float((tp * tn - fp * fn) / denom)
    return out


def reg_metrics(y_true, pred):
    y_true = np.asarray(y_true, dtype=float)
    pred = np.asarray(pred, dtype=float)
    rho = spearmanr(y_true, pred)[0] if len(y_true) > 2 else float("nan")
    mae = float(np.mean(np.abs(y_true - pred)))
    return {"spearman": float(rho), "mae": mae}


def run_rf(X, y, seed):
    """B0 RF. Returns predictions on val plus Test/OOB/Whole aurocs."""
    tr, va = stratified_split(y, seed)
    clf = RandomForestClassifier(n_estimators=500, random_state=int(seed),
                                 oob_score=True, n_jobs=-1)
    clf.fit(X[tr], y[tr])
    val_score = clf.predict_proba(X[va])[:, 1]
    whole_score = clf.predict_proba(X)[:, 1]
    m = clf_metrics(y[va], val_score)
    m["oob"] = float(getattr(clf, "oob_score_", float("nan")))
    whole = clf_metrics(y, whole_score)
    m["whole_auroc"] = whole["auroc"]
    return {"train_idx": tr, "val_idx": va, "val_score": val_score,
            "val_pred_hard": (val_score >= 0.5).astype(int), "metrics": m}


class _MlpHead:
    """Linear(d,128) -> ReLU -> Linear(128,1); local torch import by design."""

    def __init__(self, d_in, seed):
        import torch
        from torch import nn
        torch.manual_seed(int(seed))
        self.torch = torch
        self.net = nn.Sequential(nn.Linear(d_in, 128), nn.ReLU(),
                                 nn.Linear(128, 1))
        self.loss_clf = nn.BCEWithLogitsLoss()

    def fit(self, X, y, task, epochs=60, lr=1e-3, batch=256):
        import torch
        X_t = torch.tensor(X, dtype=torch.float32)
        if task == "clf":
            y_t = torch.tensor(y, dtype=torch.float32).view(-1, 1)
        else:
            y_t = torch.tensor(y, dtype=torch.float32).view(-1, 1)
        opt = torch.optim.Adam(self.net.parameters(), lr=lr)
        n = X_t.shape[0]
        self.net.train()
        for _ in range(epochs):
            perm = torch.randperm(n)
            for i in range(0, n, batch):
                sel = perm[i:i + batch]
                opt.zero_grad()
                out = self.net(X_t[sel]).view(-1)
                loss = (self.loss_clf(out, y_t[sel].view(-1)) if task == "clf"
                        else torch.nn.functional.smooth_l1_loss(out, y_t[sel].view(-1)))
                loss.backward()
                opt.step()
        self.net.eval()

    def raw_out(self, X):
        import torch
        with torch.no_grad():
            out = self.net(torch.tensor(X, dtype=torch.float32)).view(-1)
        if hasattr(out, "detach"):
            out = out.detach().cpu().numpy()
        return np.asarray(out, dtype=float)


def run_mlp(X, y, seed, task="clf", epochs=60):
    tr, va = stratified_split(y, seed)
    head = _MlpHead(X.shape[1], seed)
    head.fit(X[tr], y[tr].astype(float), task=task, epochs=epochs)
    raw = head.raw_out(X[va])
    if task == "clf":
        score = expit(raw)  # bare sigmoid, unguarded (B3 parity)
        m = clf_metrics(y[va], score)
        val_pred = score
    else:
        m = reg_metrics(y[va], raw)
        val_pred = raw
    return {"train_idx": tr, "val_idx": va, "val_score": val_pred,
            "val_pred_hard": (val_pred >= 0.5).astype(int) if task == "clf" else raw,
            "metrics": m}


def append_csv(csv_path, row_fields):
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    header = ["tag", "model", "task", "seed", "n_train", "n_val", "auroc",
              "mcc_at_0.5", "spearman", "mae", "oob", "whole_auroc", "ts"]
    import csv as _csv
    exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="") as f:
        w = _csv.writer(f)
        if not exists:
            w.writerow(header)
        w.writerow([row_fields.get(k, "") for k in header])


def _npz_bytes(ids, y, score, tag):
    import io
    buf = io.BytesIO()
    np.savez(buf, ids=np.asarray(ids), y=np.asarray(y),
             preds=np.asarray(score), tag=np.array(tag))
    return buf.getvalue()


def load_npz_dataset(path):
    d = np.load(path, allow_pickle=False)
    X = np.asarray(d["X"] if "X" in d else d["emb"], dtype=np.float32)
    y = np.asarray(d["y"])
    ids = [str(s) for s in d["ids"]] if "ids" in d else [str(i) for i in range(len(y))]
    return X, y, ids


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=["rf", "mlp"])
    ap.add_argument("--task", default="clf", choices=["clf", "reg"])
    ap.add_argument("--data", required=True, help="npz with X/y/ids")
    ap.add_argument("--tower", default="peds", help="label for tag")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--seeds", default=",".join(map(str, SEEDS_DEFAULT)))
    ap.add_argument("--epochs", type=int, default=60)
    ap.add_argument("--out-csv", default=os.path.join(rg.RESULTS_DIR, "baselines_metrics.csv"))
    ap.add_argument("--preds-dir", default=rg.PREDS_DIR)
    ap.add_argument("--dump-preds", action="store_true")
    args = ap.parse_args()

    X, y, ids = load_npz_dataset(args.data)
    results = []
    for seed in [int(s) for s in args.seeds.split(",") if s != ""]:
        tag = args.tag or ("B0_%s_%s" % (args.model, args.tower) if args.model == "rf"
                           else ("B3_%s" % args.tower if args.model == "mlp" else "B2_%s" % args.tower))
        # explicit --tag is used verbatim (caller owns the per-seed naming,
        # e.g. the trigger passes "B2_mlp_esm2_3B_seed0" with --seeds 0);
        # auto tags get the seed suffix appended.
        full_tag = tag if args.tag else "%s_seed%d" % (tag, seed)
        if args.model == "rf":
            r = run_rf(X, y, seed)
        else:
            r = run_mlp(X, y, seed, task=args.task, epochs=args.epochs)
        m = dict(r["metrics"])
        row = {"tag": full_tag, "model": args.model, "task": args.task,
               "seed": seed, "n_train": len(r["train_idx"]),
               "n_val": len(r["val_idx"]),
               "auroc": m.get("auroc", ""), "mcc_at_0.5": m.get("mcc_at_0.5", ""),
               "spearman": m.get("spearman", ""), "mae": m.get("mae", ""),
               "oob": m.get("oob", ""), "whole_auroc": m.get("whole_auroc", ""),
               "ts": time.strftime("%Y-%m-%d %H:%M:%S")}
        append_csv(args.out_csv, row)
        if args.dump_preds:
            npz_path = os.path.join(args.preds_dir, full_tag + ".npz")
            rg.purge_before_write(npz_path)
            rg.atomic_write_bytes(npz_path, _npz_bytes(
                [ids[i] for i in r["val_idx"]], y[r["val_idx"]],
                r["val_score"], full_tag))
        results.append({"tag": full_tag, "metrics": m})
        print("[baselines] %s auroc=%s mcc=%s" %
              (full_tag, m.get("auroc"), m.get("mcc_at_0.5")), flush=True)
    print("[baselines] DONE %d runs" % len(results), flush=True)


if __name__ == "__main__":
    main()
