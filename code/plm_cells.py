"""EpiCENSUS 2x2 factorial: {PEDS,PLM} x {RF,MLP} with split-lock enforcement.

Split-lock contract (REBUILD_SPEC 2/3.5): the Dolphyn split artifacts under
C:/EpiPrev/data/splits/ (test 176 rows / balanced train 2,272 / train full
3,280 / wildtype groups) are sha256-locked in results/split_locks.json.
Every cell run re-verifies all four hashes and RAISES on any drift.

Anchors (REBUILD_SPEC 4):
  peds_rf  Test/OOB/Whole 0.6760/0.7686/0.9914 parity (d<=0.02 vs paper
           0.6726/0.7624/0.9924); 5-seed test mean 0.6873±0.0185
  peds_mlp 0.6280±0.0029
"""
import os
import sys
import time
import json
import csv as _csv
import argparse
import numpy as np

_CODE_DIR = os.path.dirname(os.path.abspath(__file__))
if _CODE_DIR not in sys.path:
    sys.path.insert(0, _CODE_DIR)

import _runtime_guard as rg  # noqa: F401

from baselines import run_rf, run_mlp, clf_metrics, stratified_split

SPLIT_ARTIFACTS = ("test.csv", "train_balanced.csv", "train_full.csv",
                   "wildtype_groups.csv")


def load_split_csv(path):
    with open(path, newline="") as f:
        rows = list(_csv.DictReader(f))
    ids = [r["id"] for r in rows]
    y = np.array([int(float(r["y"])) for r in rows], dtype=int)
    return ids, y


def generate_split_lock(splits_dir, lock_path):
    lock = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "artifacts": {}}
    for name in SPLIT_ARTIFACTS:
        p = os.path.join(splits_dir, name)
        if not os.path.exists(p):
            raise FileNotFoundError("split artifact missing: %s" % p)
        with open(p, "rb") as f:
            n_rows = sum(1 for _ in f) - 1  # minus header
        lock["artifacts"][name] = {"rows": n_rows, "sha256": rg.sha256_file(p)}
    rg.atomic_write_json(lock_path, lock)
    print("[plm_cells] split lock generated at %s" % lock_path, flush=True)


def verify_split_lock(splits_dir, lock_path):
    """Mandatory pre-run gate. Raises on missing lock, row drift or hash drift."""
    if not os.path.exists(lock_path):
        raise RuntimeError("split_locks.json missing -- run --generate-lock "
                           "first; refusing to run cells unlocked")
    with open(lock_path) as f:
        lock = json.load(f)
    expected_rows = {"test.csv": 176, "train_balanced.csv": 2272,
                     "train_full.csv": 3280}
    for name in SPLIT_ARTIFACTS:
        p = os.path.join(splits_dir, name)
        if not os.path.exists(p):
            raise RuntimeError("split artifact missing: %s" % p)
        art = lock["artifacts"].get(name)
        if art is None:
            raise RuntimeError("split lock missing entry: %s" % name)
        sha = rg.sha256_file(p)
        if sha != art["sha256"]:
            raise RuntimeError("SPLIT LOCK DRIFT: %s sha256 %s != locked %s"
                               % (name, sha[:16], art["sha256"][:16]))
        if name in expected_rows and art.get("rows") != expected_rows[name]:
            raise RuntimeError("SPLIT LOCK DRIFT: %s rows %s != locked %s"
                               % (name, art.get("rows"), expected_rows[name]))
    return True


def align_matrix(ids_sorted, X, X_ids):
    """Reorder feature rows to match split id order. Strict on mismatch."""
    pos = {sid: i for i, sid in enumerate(X_ids)}
    missing = [s for s in ids_sorted if s not in pos]
    if missing:
        raise RuntimeError("feature matrix missing %d split ids (e.g. %s)"
                           % (len(missing), missing[:3]))
    return X[np.array([pos[s] for s in ids_sorted])]


def append_cell_row(csv_path, row):
    header = ["ts", "cell", "seed", "n_train", "n_test", "auroc", "mcc",
              "oob", "whole_auroc"]
    exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="") as f:
        w = _csv.writer(f)
        if not exists:
            w.writerow(header)
        w.writerow([row.get(k, "") for k in header])


def run_cell(cell, feats, ids_sorted, y_sorted, seed, balanced_ids=None,
             balanced_y=None):
    """One factorial cell. feats must already be id-aligned to the split.

    RF cells train on train_full (Dolphyn parity: Test/OOB/Whole).
    MLP cells train on the balanced train set, evaluate on test.
    """
    if cell == "peds_rf":
        r = run_rf(feats, y_sorted, seed)  # uses stratified_split internally
        m = r["metrics"]
        return {"auroc": m["auroc"], "mcc": m["mcc_at_0.5"],
                "oob": m.get("oob", ""), "whole_auroc": m.get("whole_auroc", ""),
                "n_train": len(r["train_idx"]), "n_test": len(r["val_idx"])}
    if cell == "peds_mlp":
        # Dolphyn-style fixed split: balanced train -> test, seed = model seed
        Xtr, ytr = feats, y_sorted
        tr_pos = set(balanced_ids or [])
        if tr_pos:
            pos = {s: i for i, s in enumerate(ids_sorted)}
            sel = np.array([pos[s] for s in balanced_ids if s in pos])
            Xtr, ytr = feats[sel], y_sorted[sel]
            test_sel = np.array([i for i, s in enumerate(ids_sorted)
                                 if s not in tr_pos])
        else:
            _, test_sel = stratified_split(y_sorted, 12345)  # fallback
        h = _train_head(Xtr, ytr, seed)
        score = h(feats[test_sel])
        m = clf_metrics(y_sorted[test_sel], score)
        return {"auroc": m["auroc"], "mcc": m["mcc_at_0.5"], "oob": "",
                "whole_auroc": "", "n_train": int(len(Xtr)),
                "n_test": int(len(test_sel))}
    if cell in ("plm_rf", "plm_mlp"):
        # PLM cells: balanced train -> test, 5 model seeds (anchors
        # peds_rf/peds_mlp style means come from the PEDS feature variants)
        tr_pos = set(balanced_ids or [])
        test_sel = np.array([i for i, s in enumerate(ids_sorted)
                             if s not in tr_pos]) if tr_pos else None
        if cell == "plm_rf":
            r = run_rf(feats, y_sorted, seed)
            m = r["metrics"]
            return {"auroc": m["auroc"], "mcc": m["mcc_at_0.5"],
                    "oob": m.get("oob", ""),
                    "whole_auroc": m.get("whole_auroc", ""),
                    "n_train": len(r["train_idx"]), "n_test": len(r["val_idx"])}
        Xtr, ytr = feats, y_sorted
        if tr_pos:
            pos = {s: i for i, s in enumerate(ids_sorted)}
            sel = np.array([pos[s] for s in balanced_ids if s in pos])
            Xtr, ytr = feats[sel], y_sorted[sel]
        h = _train_head(Xtr, ytr, seed)
        score = h(feats[test_sel])
        m = clf_metrics(y_sorted[test_sel], score)
        return {"auroc": m["auroc"], "mcc": m["mcc_at_0.5"], "oob": "",
                "whole_auroc": "", "n_train": int(len(Xtr)),
                "n_test": int(len(test_sel))}
    raise ValueError("unknown cell: %s" % cell)


def _train_head(X, y, seed, epochs=60):
    """Train MLP head on full given set; return scoring closure."""
    from baselines import _MlpHead
    from scipy.special import expit
    head = _MlpHead(X.shape[1], seed)
    head.fit(X, np.asarray(y, float), task="clf", epochs=epochs)

    def score(Xq):
        return expit(head.raw_out(Xq))
    return score


def load_feats(spec):
    """--feats name=path; npz(X,ids) or npy + separate --ids."""
    path = spec.split("=", 1)[1]
    if path.endswith(".npz"):
        d = np.load(path, allow_pickle=False)
        return np.asarray(d["X"], dtype=np.float32), [str(s) for s in d["ids"]]
    X = np.load(path).astype(np.float32)
    return X, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cell", required=True,
                    choices=["peds_rf", "peds_mlp", "plm_rf", "plm_mlp", "all"])
    ap.add_argument("--feats", required=True, help="name=path.npz(X,ids)")
    ap.add_argument("--splits-dir", default=rg.SPLITS_DIR)
    ap.add_argument("--lock", default=os.path.join(rg.RESULTS_DIR, "split_locks.json"))
    ap.add_argument("--generate-lock", action="store_true")
    ap.add_argument("--seeds", default="0,1,2,3,4")
    ap.add_argument("--out-csv", default=os.path.join(rg.RESULTS_DIR, "plm_vs_rf_metrics.csv"))
    args = ap.parse_args()

    lock_path = args.lock
    if args.generate_lock:
        generate_split_lock(args.splits_dir, lock_path)
        return

    # MANDATORY per-run gate: all four hashes re-verified before ANY cell runs
    verify_split_lock(args.splits_dir, lock_path)
    print("[plm_cells] split-lock 4/4 verified", flush=True)

    X, X_ids = load_feats(args.feats)
    test_ids, test_y = load_split_csv(os.path.join(args.splits_dir, "test.csv"))
    bal_ids, _ = load_split_csv(os.path.join(args.splits_dir, "train_balanced.csv"))
    full_ids, full_y = load_split_csv(os.path.join(args.splits_dir, "train_full.csv"))

    # union id space = train_full + test (test disjoint); align once
    all_ids = full_ids + test_ids
    all_y = np.concatenate([full_y, test_y])
    if X_ids is None:
        raise RuntimeError("feature npz must carry ids for strict alignment")
    X_aligned = align_matrix(all_ids, X, X_ids)

    cells = (["peds_rf", "peds_mlp", "plm_rf", "plm_mlp"]
             if args.cell == "all" else [args.cell])
    seeds = [int(s) for s in args.seeds.split(",") if s != ""]
    for cell in cells:
        for seed in seeds:
            res = run_cell(cell, X_aligned, all_ids, all_y, seed,
                           balanced_ids=bal_ids)
            row = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "cell": cell,
                   "seed": seed, "n_train": res["n_train"],
                   "n_test": res["n_test"], "auroc": res["auroc"],
                   "mcc": res["mcc"], "oob": res["oob"],
                   "whole_auroc": res["whole_auroc"]}
            append_cell_row(args.out_csv, row)
            print("[plm_cells] %s seed%d auroc=%s" % (cell, seed, res["auroc"]),
                  flush=True)
    print("[plm_cells] DONE cells=%s seeds=%s" % (cells, seeds), flush=True)


if __name__ == "__main__":
    main()
