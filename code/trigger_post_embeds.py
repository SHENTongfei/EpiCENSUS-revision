"""EpiCENSUS post-embeds trigger (rebuild).

Watches the embedding manifest; when all towers are complete it chains:
  B2/B3 x 5 seeds  ->  fusion ladder  ->  Y2 calibration
with strict idempotency (session-15 lesson):
  - B2/B3 dedup by CSV tag (B2_mlp_esm2_3B_seedN / B3_mlp_esmc_600m_seedN /
    B3_mlp_esm3_sm_seedN)
  - fusion dedup by (mode, plms, seed) via fuse_plm.row_exists
Ownership: trigger.lock with owner.pid + ctypes liveness (same contract as
chain_driver).  Long runs must be wrapped by gpuq (heartbeat 1200s).
"""
import os
import sys
import json
import time
import csv as _csv
import argparse
import subprocess
import numpy as np

_CODE_DIR = os.path.dirname(os.path.abspath(__file__))
if _CODE_DIR not in sys.path:
    sys.path.insert(0, _CODE_DIR)

import _runtime_guard as rg  # noqa: F401

from chain_driver import tower_complete, PY_EXE

TRIGGER_LOCK = os.path.join(rg.GPUQ_DIR, "trigger.lock")
TOWERS = ("esm2_3B", "esmc_600m", "esm3_sm")
B_TAGS = {"esm2_3B": "B2_mlp_esm2_3B", "esmc_600m": "B3_mlp_esmc_600m",
          "esm3_sm": "B3_mlp_esm3_sm"}
FUSION_SEEDS = (0, 1)
STACK_SEEDS = (0, 1, 2, 3, 4)
FUSION_MODES = ("single:esm2_3B", "single:esmc_600m", "single:esm3_sm",
                "concat", "zca_concat", "sag", "full", "full_minus_esmc",
                "full_minus_esm3")


def assemble_tower(out_dir, tower, labels_path, assembled_dir):
    """Concat chunk npys into one meanmax matrix, id-aligned with labels.
    Returns npz path with X/y/ids.  purge-before-write, idempotent."""
    tdir = os.path.join(out_dir, tower)
    mpath = os.path.join(tdir, "manifest.json")
    with open(mpath) as f:
        manifest = json.load(f)
    chunks = sorted(manifest.items(), key=lambda kv: int(kv[0]))
    mats, ids = [], []
    for _, entry in chunks:
        arr = np.load(os.path.join(tdir, entry["file"]))
        mats.append(arr)
        ids.extend(entry["ids"])
    X = np.concatenate(mats, axis=0)
    ids = np.array(ids)
    # label alignment (strict)
    ld = np.load(labels_path, allow_pickle=False)
    l_ids = np.array([str(s) for s in ld["ids"]])
    l_y = np.asarray(ld["y"])
    pos = {s: i for i, s in enumerate(l_ids)}
    missing = [s for s in ids if s not in pos]
    if missing:
        raise RuntimeError("labels missing %d embedding ids (e.g. %s)"
                           % (len(missing), missing[:3]))
    y = l_y[np.array([pos[s] for s in ids])]
    os.makedirs(assembled_dir, exist_ok=True)
    path = os.path.join(assembled_dir, "%s_data.npz" % tower)
    import io
    buf = io.BytesIO()
    # 'X' for baselines.load_npz_dataset, 'emb' for fuse_plm.load_embedding
    np.savez(buf, X=X.astype(np.float32), emb=X.astype(np.float32), y=y,
             ids=ids)
    rg.atomic_write_bytes(path, buf.getvalue())
    return path


def csv_tags(csv_path, col="tag"):
    if not os.path.exists(csv_path):
        return set()
    with open(csv_path, newline="") as f:
        return {r.get(col, "") for r in _csv.DictReader(f)}


def b_targets(data_dir, baselines_csv, b_seed_count=5):
    """(tower, seed) pairs still missing from baselines CSV."""
    have = csv_tags(baselines_csv)
    targets = []
    for tower in TOWERS:
        data = os.path.join(data_dir, "%s_data.npz" % tower)
        if not os.path.exists(data):
            continue
        for seed in range(b_seed_count):
            tag = "%s_seed%d" % (B_TAGS[tower], seed)
            if tag not in have:
                targets.append((tower, seed))
    return targets


def run_b2b3(targets, data_dir, baselines_csv, preds_dir, log):
    for tower, seed in targets:
        data = os.path.join(data_dir, "%s_data.npz" % tower)
        cmd = [PY_EXE, os.path.join(_CODE_DIR, "baselines.py"),
               "--model", "mlp", "--task", "clf", "--data", data,
               "--tower", B_TAGS[tower], "--seeds", str(seed),
               "--tag", "%s_seed%d" % (B_TAGS[tower], seed),
               "--out-csv", baselines_csv, "--dump-preds",
               "--preds-dir", preds_dir]
        rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT)
        if rc != 0:
            raise RuntimeError("baselines %s seed%d rc=%d" % (tower, seed, rc))


def fusion_targets(fusion_csv, fusion_modes=None, stack_seeds=None):
    """Fusion runs still missing, keyed by (mode, seed)."""
    fusion_modes = fusion_modes or FUSION_MODES
    stack_seeds = stack_seeds or STACK_SEEDS
    targets = []
    for mode in fusion_modes:
        for seed in FUSION_SEEDS:
            if not _fusion_row_exists(fusion_csv, mode, seed):
                targets.append((mode, seed))
    for seed in stack_seeds:
        if not _fusion_row_exists(fusion_csv, "logit_stack", seed):
            targets.append(("logit_stack", seed))
    return targets


def _fusion_row_exists(csv_path, mode, seed):
    if not os.path.exists(csv_path):
        return False
    with open(csv_path, newline="") as f:
        for r in _csv.DictReader(f):
            if r.get("mode") == mode and str(r.get("seed")) == str(seed):
                return True
    return False


def run_fusion(targets, emb_args, y_path, fusion_csv, preds_dir, log):
    for mode, seed in targets:
        cmd = [PY_EXE, os.path.join(_CODE_DIR, "fuse_plm.py"),
               "--y", y_path, "--mode", mode, "--task", "clf",
               "--seed", str(seed), "--out-csv", fusion_csv,
               "--dump-preds", "--preds-dir", preds_dir, "--tag",
               "%s_seed%d" % (mode.replace(":", "_"), seed)]
        for a in emb_args:
            cmd += ["--emb", a]
        rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT)
        if rc != 0:
            raise RuntimeError("fusion %s seed%d rc=%d" % (mode, seed, rc))


def run_y2(preds_dir, y2_csv, log, names):
    spec = []
    for name in names:
        p = os.path.join(preds_dir, name + ".npz")
        if os.path.exists(p):
            spec += ["--preds", "%s=%s" % (name, p)]
    if not spec:
        return
    cmd = [PY_EXE, os.path.join(_CODE_DIR, "y2_calibration.py")] + spec + \
          ["--out-csv", y2_csv]
    rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT)
    if rc != 0:
        raise RuntimeError("y2 rc=%d" % rc)


def wait_for_manifest(out_dir, n_unique, chunk_size, timeout_s, poll_s=60):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if all(tower_complete(out_dir, t, n_unique, chunk_size)
               for t in TOWERS):
            return True
        print("[trigger] manifest incomplete, waiting %ds" % poll_s,
              flush=True)
        time.sleep(poll_s)
    return False


def _write_labels_only(labels_path, out_path):
    ld = np.load(labels_path, allow_pickle=False)
    import io
    buf = io.BytesIO()
    np.savez(buf, y=ld["y"], ids=ld["ids"])
    rg.atomic_write_bytes(out_path, buf.getvalue())


def _pipeline(emb_dir, labels_path, n_unique, chunk_size, baselines_csv,
              fusion_csv, y2_csv, assembled_dir, preds_dir, log_path,
              b_seed_count=5, fusion_modes=None, stack_seeds=None,
              y2_names=None):
    """One trigger pass: assemble -> B2/B3 -> fusion ladder -> Y2.
    Idempotent: repeated passes add zero rows."""
    os.makedirs(rg.LOGS_DIR, exist_ok=True)
    # 1. assemble per-tower matrices
    tower_data = []
    for tower in TOWERS:
        if tower_complete(emb_dir, tower, n_unique, chunk_size):
            path = assemble_tower(emb_dir, tower, labels_path, assembled_dir)
            tower_data.append((tower, path))
            print("[trigger] assembled %s" % tower, flush=True)
    if not tower_data:
        print("[trigger] no complete towers yet, nothing to do", flush=True)
        return 0
    n_runs = 0
    # 2. B2/B3 (idempotent by tag)
    with open(log_path, "a") as log:
        targets = b_targets(assembled_dir, baselines_csv, b_seed_count)
        print("[trigger] B2/B3 targets: %d" % len(targets), flush=True)
        run_b2b3(targets, assembled_dir, baselines_csv, preds_dir, log)
        n_runs += len(targets)
    # 3. fusion ladder (idempotent by mode+plms+seed)
    emb_args = ["%s=%s" % (t, os.path.join(assembled_dir, "%s_data.npz" % t))
                for t, _ in tower_data]
    y_path = os.path.join(assembled_dir, "labels.npz")
    _write_labels_only(labels_path, y_path)
    with open(log_path, "a") as log:
        targets = fusion_targets(fusion_csv, fusion_modes, stack_seeds)
        print("[trigger] fusion targets: %d" % len(targets), flush=True)
        run_fusion(targets, emb_args, y_path, fusion_csv, preds_dir, log)
        n_runs += len(targets)
    # 4. Y2 on B3 esm3 + stack preds (defaults) or the given names
    names = y2_names or (
        ["%s_seed%d" % (B_TAGS["esm3_sm"], s) for s in range(5)] +
        ["logit_stack_seed%d" % s for s in STACK_SEEDS])
    with open(log_path, "a") as log:
        run_y2(preds_dir, y2_csv, log, names)
    return n_runs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emb-dir", default=rg.EMB_DIR)
    ap.add_argument("--labels", default=os.path.join(rg.DATA_DIR, "labels.npz"))
    ap.add_argument("--chunk-size", type=int, default=104)
    ap.add_argument("--n-unique", type=int, default=3433)
    ap.add_argument("--wait", action="store_true")
    ap.add_argument("--wait-timeout", type=int, default=6 * 3600)
    ap.add_argument("--baselines-csv",
                    default=os.path.join(rg.RESULTS_DIR, "baselines_metrics.csv"))
    ap.add_argument("--fusion-csv",
                    default=os.path.join(rg.RESULTS_DIR, "fusion_metrics.csv"))
    ap.add_argument("--y2-csv",
                    default=os.path.join(rg.RESULTS_DIR, "y2_calibration.csv"))
    ap.add_argument("--assembled-dir", default=os.path.join(
        rg.DATA_DIR, "peds_15mer", "assembled"))
    ap.add_argument("--preds-dir", default=rg.PREDS_DIR)
    args = ap.parse_args()

    if not rg.make_lock(TRIGGER_LOCK, name="owner"):
        print("[trigger] live trigger already holds the lock, yield",
              flush=True)
        sys.exit(0)
    try:
        log_path = os.path.join(rg.LOGS_DIR, "trigger_%s.log"
                                % time.strftime("%m%d_%H%M"))
        if args.wait:
            if not wait_for_manifest(args.emb_dir, args.n_unique,
                                     args.chunk_size, args.wait_timeout):
                print("[trigger] manifest wait timeout", flush=True)
                sys.exit(4)
        _pipeline(args.emb_dir, args.labels, args.n_unique, args.chunk_size,
                  args.baselines_csv, args.fusion_csv, args.y2_csv,
                  args.assembled_dir, args.preds_dir, log_path)
        print("[trigger] ALL DONE", flush=True)
    finally:
        import shutil
        try:
            with open(os.path.join(TRIGGER_LOCK, "owner.pid")) as f:
                mine = int(f.read().strip()) == os.getpid()
        except Exception:
            mine = False
        if mine:
            shutil.rmtree(TRIGGER_LOCK, ignore_errors=True)


def smoke():
    """Synthetic end-to-end trigger smoke (CPU, tiny): fake manifests +
    chunks -> assemble -> B (1 seed) -> 1 fusion mode + stack seed0 -> Y2.
    Second pass must add ZERO runs (idempotency proof)."""
    import shutil
    import contextlib
    import io
    root = os.path.join(rg.DATA_DIR, "smoke_trigger")
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(root, exist_ok=True)
    rng = np.random.RandomState(9)
    n, d = 300, 24
    ids = np.array(["p%04d" % i for i in range(n)])
    y = (rng.rand(n) > 0.96).astype(int)
    labels = os.path.join(root, "labels.npz")
    buf = io.BytesIO()
    np.savez(buf, y=y, ids=ids)
    rg.atomic_write_bytes(labels, buf.getvalue())
    # fake complete towers: one manifest + one chunk each
    emb_dir = os.path.join(root, "emb")
    from extract_peds_embeds import meanmax_pool
    for tower, dim in (("esm2_3B", 2560), ("esmc_600m", 1152),
                       ("esm3_sm", 1536)):
        tdir = os.path.join(emb_dir, tower)
        os.makedirs(tdir, exist_ok=True)
        X = rng.randn(n, dim).astype(np.float32) + y[:, None] * 0.8
        chunk_path = os.path.join(tdir, "chunk_000.npy")
        with open(chunk_path, "wb") as f:
            np.save(f, X)
        rg.atomic_write_json(os.path.join(tdir, "manifest.json"),
                             {"0": {"file": "chunk_000.npy", "rows": n,
                                    "ids": [str(s) for s in ids]}})
    baselines_csv = os.path.join(root, "baselines_metrics.csv")
    fusion_csv = os.path.join(root, "fusion_metrics.csv")
    y2_csv = os.path.join(root, "y2_calibration.csv")
    preds_dir = os.path.join(root, "preds")
    assembled = os.path.join(root, "assembled")
    log_path = os.path.join(root, "trigger_smoke.log")
    out = {}
    n1 = _pipeline(emb_dir, labels, n, n, baselines_csv, fusion_csv, y2_csv,
                   assembled, preds_dir, log_path, b_seed_count=1,
                   fusion_modes=("single:esm2_3B",), stack_seeds=(0,),
                   y2_names=["B2_mlp_esm2_3B_seed0", "logit_stack_seed0"])
    out["first_pass_runs"] = n1
    n2 = _pipeline(emb_dir, labels, n, n, baselines_csv, fusion_csv, y2_csv,
                   assembled, preds_dir, log_path, b_seed_count=1,
                   fusion_modes=("single:esm2_3B",), stack_seeds=(0,),
                   y2_names=["B2_mlp_esm2_3B_seed0", "logit_stack_seed0"])
    out["second_pass_runs"] = n2
    out["idempotent"] = bool(n2 == 0)
    out["b_rows"] = sum(1 for _ in open(baselines_csv)) - 1
    out["fusion_rows"] = sum(1 for _ in open(fusion_csv)) - 1
    out["y2_rows"] = sum(1 for _ in open(y2_csv)) - 1
    out["y2_has_mcc"] = "mcc" in open(y2_csv).read()
    rg.atomic_write_json(os.path.join(root, "smoke_result.json"), out)
    print("[trigger-smoke] %s" % out, flush=True)
    assert out["idempotent"], "second pass was not a no-op"
    print("[trigger-smoke] PASS (assemble/B/fusion/y2 + dedup)", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    args, _ = ap.parse_known_args()
    if args.smoke:
        smoke()
    else:
        main()
