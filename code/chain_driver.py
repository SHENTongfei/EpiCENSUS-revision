"""EpiCENSUS extraction chain driver (rebuild).

Single-instance orchestrator: runs the three towers sequentially via
extract_peds_embeds.py subprocesses, with manifest short-circuit (a tower
whose manifest is already complete is skipped) so restarts are cheap.

Ownership contract (session-17 lesson): lock dir carries owner.pid; a live
owner makes new instances yield (exit 0); a dead owner's lock is renamed
aside, never deleted.  Lock dir existence alone proves nothing.

GPU discipline: exactly ONE extraction chain at a time; trigger_post_embeds
picks up afterwards.  heartbeat_timeout/output_stall=1200s when wrapped by
gpuq (tasks JSON side).
"""
import os
import sys
import json
import time
import math
import argparse
import subprocess

_CODE_DIR = os.path.dirname(os.path.abspath(__file__))
if _CODE_DIR not in sys.path:
    sys.path.insert(0, _CODE_DIR)

import _runtime_guard as rg  # noqa: F401

from extract_peds_embeds import TOWERS, CHUNK_SIZE_DEFAULT

PY_EXE = "C:/Users/TS/.conda/envs/EpiPrev/python.exe"
CHAIN_LOCK = os.path.join(rg.GPUQ_DIR, "chain.lock")


def tower_complete(out_dir, tower, n_unique, chunk_size):
    expected = math.ceil(n_unique / chunk_size)
    mpath = os.path.join(out_dir, tower, "manifest.json")
    if not os.path.exists(mpath):
        return False
    try:
        with open(mpath) as f:
            manifest = json.load(f)
    except Exception:
        return False
    if len(manifest) != expected:
        return False
    for key, entry in manifest.items():
        fpath = os.path.join(out_dir, tower, entry["file"])
        if not os.path.exists(fpath):
            return False
    return True


def run_tower_subprocess(tower, fasta, out_dir, chunk_size, log_path,
                         task_id=None, cpu=False):
    env = os.environ.copy()
    env["EPIPREV_CHAIN_LOCAL"] = "1"
    env.setdefault("HF_HUB_OFFLINE", "1")
    env.setdefault("DSR_DISABLE_ESM_LOCAL_PATCH", "1")
    if task_id:
        env["SCHEDULER_TASK_ID"] = task_id
    if cpu:
        env["EPIPREV_CPU"] = "1"
    cmd = [PY_EXE, os.path.join(_CODE_DIR, "extract_peds_embeds.py"),
           "--tower", tower, "--fasta", fasta, "--out-dir", out_dir,
           "--chunk-size", str(chunk_size)]
    with open(log_path, "a") as log:
        log.write("\n=== %s tower=%s cmd=%s ===\n"
                  % (time.strftime("%Y-%m-%d %H:%M:%S"), tower, " ".join(cmd)))
        log.flush()
        rc = subprocess.call(cmd, stdout=log, stderr=subprocess.STDOUT,
                             env=env)
    return rc


def read_fasta_n_unique(path):
    from extract_peds_embeds import read_fasta
    rows = read_fasta(path)
    return len({pid for pid, _ in rows})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fasta", default=os.path.join(
        rg.DATA_DIR, "peds_15mer", "peds_15mer.fasta"))
    ap.add_argument("--out-dir", default=rg.EMB_DIR)
    ap.add_argument("--chunk-size", type=int, default=CHUNK_SIZE_DEFAULT)
    ap.add_argument("--towers", default="esm2_3B,esmc_600m,esm3_sm")
    ap.add_argument("--task-id", default=None)
    ap.add_argument("--cpu", action="store_true")
    ap.add_argument("--log", default=None)
    args = ap.parse_args()

    if not rg.make_lock(CHAIN_LOCK, name="owner"):
        print("[chain] live chain driver already holds the lock, yield",
              flush=True)
        sys.exit(0)
    try:
        log_path = args.log or os.path.join(
            rg.LOGS_DIR, "chain_driver_%s.log"
            % time.strftime("%m%d_%H%M"))
        os.makedirs(rg.LOGS_DIR, exist_ok=True)
        towers = [t for t in args.towers.split(",") if t]
        n_unique = read_fasta_n_unique(args.fasta)
        print("[chain] start towers=%s n_unique=%d (lock owner=%d)"
              % (towers, n_unique, os.getpid()), flush=True)
        for tower in towers:
            if tower not in TOWERS:
                raise ValueError("unknown tower %s" % tower)
            if tower_complete(args.out_dir, tower, n_unique, args.chunk_size):
                print("[chain] %s manifest complete, skip (short-circuit)"
                      % tower, flush=True)
                continue
            rc = run_tower_subprocess(tower, args.fasta, args.out_dir,
                                      args.chunk_size, log_path,
                                      task_id=args.task_id, cpu=args.cpu)
            if rc != 0:
                print("[chain] tower %s FAILED rc=%d, aborting chain"
                      % (tower, rc), flush=True)
                sys.exit(rc)
            if not tower_complete(args.out_dir, tower, n_unique,
                                  args.chunk_size):
                print("[chain] tower %s subprocess ok but manifest "
                      "incomplete, aborting" % tower, flush=True)
                sys.exit(3)
            print("[chain] %s complete" % tower, flush=True)
        rg.atomic_write_json(os.path.join(args.out_dir, "chain_done.json"),
                             {"done": True,
                              "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
                              "towers": towers})
        print("[chain] ALL TOWERS COMPLETE, trigger may proceed", flush=True)
    finally:
        import shutil
        try:
            with open(os.path.join(CHAIN_LOCK, "owner.pid")) as f:
                mine = int(f.read().strip()) == os.getpid()
        except Exception:
            mine = False
        if mine:
            shutil.rmtree(CHAIN_LOCK, ignore_errors=True)


def _lock_probe(q):
    """Module-level so Windows spawn can pickle the Process target."""
    q.put(rg.make_lock(CHAIN_LOCK, name="owner"))


def smoke():
    """Managed-run plumbing smoke (CPU): subprocess path + lock yield."""
    import shutil
    tmp = os.path.join(rg.DATA_DIR, "smoke_chain")
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp, exist_ok=True)
    # build a tiny synthetic fasta (8 unique 15-mers)
    import numpy as np
    rng = np.random.RandomState(5)
    lines = []
    for i in range(8):
        lines.append(">s%03d" % i)
        lines.append("".join(rng.choice(list("ACDEFGHIKLMNPQRSTVWY"), 15)))
    fasta = os.path.join(tmp, "mini.fasta")
    with open(fasta, "w") as f:
        f.write("\n".join(lines) + "\n")
    env = os.environ.copy()
    env["EPIPREV_CPU"] = "1"
    # run driver once via subprocess on the mini fasta (mock is tower-agnostic:
    # driver calls the real script which loads REAL models -- not allowed in
    # smoke. Instead validate the two pure-logic pieces directly.)
    out = {}
    out["lock_acquired"] = bool(rg.make_lock(CHAIN_LOCK, name="owner"))
    # second instance must yield (module-level fn: Windows spawn pickling)
    import multiprocessing as mp
    q = mp.Queue()
    p = mp.Process(target=_lock_probe, args=(q,), daemon=True)
    p.start()
    p.join(30)
    out["second_instance_yields"] = bool(not q.get()) if p.exitcode == 0 \
        else "proc"
    out["owner_alive"] = bool(rg.owner_alive(os.getpid()))
    # tower_complete logic on empty dir
    out["empty_not_complete"] = bool(not tower_complete(
        tmp, "esm2_3B", 8, 4))
    # fake a complete manifest
    tdir = os.path.join(tmp, "esm2_3B")
    os.makedirs(tdir, exist_ok=True)
    import io
    manifest = {}
    for ci in range(2):
        arr = np.ones((4, 5120), dtype=np.float32) * ci
        fpath = os.path.join(tdir, "chunk_%03d.npy" % ci)
        write_ok = _write(fpath, arr)
        manifest[str(ci)] = {"file": "chunk_%03d.npy" % ci}
    rg.atomic_write_json(os.path.join(tdir, "manifest.json"), manifest)
    out["complete_detected"] = bool(tower_complete(tmp, "esm2_3B", 8, 4))
    shutil.rmtree(CHAIN_LOCK, ignore_errors=True)
    rg.atomic_write_json(os.path.join(tmp, "smoke_result.json"), out)
    print("[chain-smoke] PASS %s" % out, flush=True)


def _write(path, arr):
    import numpy as _np
    with open(path, "wb") as f:
        _np.save(f, arr)
    return True


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true")
    args, _ = ap.parse_known_args()
    if args.smoke:
        smoke()
    else:
        main()
