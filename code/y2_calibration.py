"""EpiCENSUS Y2 threshold calibration (rebuild).

Within-val stratified 2-fold cross-fitting (anti-optimism): fold A picks the
threshold, fold B is scored with it, then roles swap; metrics are pooled
out-of-fold.  Two coexisting strategies (memory ruling):
  - mcc_optimal  : frozen portable threshold
  - topk_10pct   : fixed-budget screening (top 10% predicted prob -> 1)
plus topk_0.5pct reported for the screening-enrichment story.

Anchors (REBUILD_SPEC 4): B3 mcc 0.0851 / logit_stack 0.0883 at topk_10pct;
precision@topk_0.5pct ~0.0514 (~13x prevalence).

External discipline: external sets consume the FROZEN threshold/strategy
as-is -- zero retraining, zero recalibration, zero seed selection.
"""
import os
import sys
import time
import csv as _csv
import argparse
import numpy as np

_CODE_DIR = os.path.dirname(os.path.abspath(__file__))
if _CODE_DIR not in sys.path:
    sys.path.insert(0, _CODE_DIR)

import _runtime_guard as rg  # noqa: F401

from baselines import stratified_split


def mcc(y_true, y_pred):
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    tp = int(np.sum((y_pred == 1) & (y_true == 1)))
    tn = int(np.sum((y_pred == 0) & (y_true == 0)))
    fp = int(np.sum((y_pred == 1) & (y_true == 0)))
    fn = int(np.sum((y_pred == 0) & (y_true == 1)))
    den = np.sqrt(float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return 0.0 if den == 0 else float((tp * tn - fp * fn) / den)


def prf(y_true, y_pred):
    y_true = np.asarray(y_true).astype(int)
    y_pred = np.asarray(y_pred).astype(int)
    tp = int(np.sum((y_pred == 1) & (y_true == 1)))
    fp = int(np.sum((y_pred == 1) & (y_true == 0)))
    fn = int(np.sum((y_pred == 0) & (y_true == 1)))
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    return prec, rec


def best_mcc_threshold(y_true, score):
    """Exhaustive sweep over candidate thresholds (unique scores + midpoints)."""
    y_true = np.asarray(y_true).astype(int)
    s = np.asarray(score, float)
    uniq = np.unique(s)
    if len(uniq) > 2000:  # cap sweep cost on dense scores
        uniq = np.quantile(s, np.linspace(0, 1, 2001))
    cands = np.concatenate([[uniq[0] - 1e-9],
                            (uniq[:-1] + uniq[1:]) / 2.0,
                            [uniq[-1] + 1e-9]])
    best_t, best_m = 0.5, -1.0
    for t in cands:
        m = mcc(y_true, (s >= t).astype(int))
        if m > best_m:
            best_m, best_t = m, float(t)
    return best_t, best_m


def calibrate(name, preds, y, seed=0):
    """Returns list of result rows for one prediction set."""
    preds = np.asarray(preds, float)
    y = np.asarray(y).astype(int)
    rows = []
    fold_a, fold_b = stratified_split(y, seed=seed, val_frac=0.5)
    # --- mcc_optimal with 2-fold cross-fitting (OOF pooled) ---
    t_a, _ = best_mcc_threshold(y[fold_a], preds[fold_a])
    t_b, _ = best_mcc_threshold(y[fold_b], preds[fold_b])
    oof = np.zeros_like(y, dtype=int)
    oof[fold_b] = (preds[fold_b] >= t_a).astype(int)  # calibrate on A, score B
    oof[fold_a] = (preds[fold_a] >= t_b).astype(int)  # calibrate on B, score A
    prec, rec = prf(y, oof)
    rows.append({"name": name, "strategy": "mcc_optimal_xfold",
                 "threshold": "%.6g/%.6g" % (t_b, t_a), "mcc": mcc(y, oof),
                 "precision": prec, "recall": rec,
                 "prevalence": float(y.mean()), "n": int(len(y))})
    # also the naive full-val threshold for reference (upper bound, non-OOF)
    t_full, m_full = best_mcc_threshold(y, preds)
    prec, rec = prf(y, (preds >= t_full).astype(int))
    rows.append({"name": name, "strategy": "mcc_optimal_fullval_ref",
                 "threshold": "%.6g" % t_full, "mcc": m_full,
                 "precision": prec, "recall": rec,
                 "prevalence": float(y.mean()), "n": int(len(y))})
    # --- fixed-budget topk (no fitting; budget is the strategy) ---
    for label, frac in (("topk_10pct", 0.10), ("topk_0.5pct", 0.005)):
        k = max(1, int(round(len(y) * frac)))
        top = np.argsort(-preds)[:k]
        hard = np.zeros_like(y, dtype=int)
        hard[top] = 1
        prec, rec = prf(y, hard)
        rows.append({"name": name, "strategy": label, "threshold": "top%d" % k,
                     "mcc": mcc(y, hard), "precision": prec, "recall": rec,
                     "prevalence": float(y.mean()), "n": int(len(y))})
    return rows


CSV_HEADER = ["ts", "name", "strategy", "threshold", "mcc", "precision",
              "recall", "prevalence", "n"]


def append_rows(csv_path, rows):
    exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="") as f:
        w = _csv.writer(f)
        if not exists:
            w.writerow(CSV_HEADER)
        for r in rows:
            w.writerow([time.strftime("%Y-%m-%d %H:%M:%S")] +
                       [r.get(k, "") for k in CSV_HEADER[1:]])


def load_preds(path):
    d = np.load(path, allow_pickle=False)
    return np.asarray(d["preds"], float), np.asarray(d["y"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preds", action="append", required=True,
                    help="name=path.npz(preds,y), repeatable")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out-csv", default=os.path.join(rg.RESULTS_DIR, "y2_calibration.csv"))
    args = ap.parse_args()

    all_rows = []
    for spec in args.preds:
        name, path = spec.split("=", 1)
        preds, y = load_preds(path)
        rows = calibrate(name, preds, y, seed=args.seed)
        append_rows(args.out_csv, rows)
        all_rows += rows
        for r in rows:
            print("[y2] %s %s mcc=%.4f prec=%.4f" %
                  (r["name"], r["strategy"], r["mcc"], r["precision"]),
                  flush=True)
    print("[y2] DONE %d rows" % len(all_rows), flush=True)


if __name__ == "__main__":
    main()
