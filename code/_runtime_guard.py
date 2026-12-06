"""Shared runtime guard for EpiCENSUS rebuild modules.

Provides environment enforcement, atomic writes, liveness checks and
hashing helpers used by every module under C:/EpiPrev/code/.

All code English. Absolute paths only. No GPU side effects here.
"""
import os
import sys
import time
import json
import hashlib
import ctypes
import tempfile

_CODE_DIR = os.path.dirname(os.path.abspath(__file__))
if _CODE_DIR not in sys.path:
    sys.path.insert(0, _CODE_DIR)

# --- environment enforcement (idempotent) ---------------------------------
os.environ.setdefault("HF_HUB_OFFLINE", "1")
# L0 fix 2026-09-10: the DSR sitecustomize patch (reroutes esm SDK data_root
# to local C: weights) is REQUIRED for esmc/esm3 registry builders.  Forcing
# "1" here disabled the patch for every child process and broke loading.
os.environ.setdefault("DSR_DISABLE_ESM_LOCAL_PATCH", "0")
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("PYTHONHASHSEED", "0")

EPICENSUS_ROOT = "C:/EpiPrev"
CODE_DIR = os.path.join(EPICENSUS_ROOT, "code")
DATA_DIR = os.path.join(EPICENSUS_ROOT, "data")
RESULTS_DIR = os.path.join(EPICENSUS_ROOT, "results")
SPLITS_DIR = os.path.join(DATA_DIR, "splits")
EMB_DIR = os.path.join(DATA_DIR, "peds_15mer", "embeddings")
PREDS_DIR = os.path.join(RESULTS_DIR, "preds")
LOGS_DIR = os.path.join(RESULTS_DIR, "logs")
GPUQ_DIR = os.path.join(EPICENSUS_ROOT, "gpuq")

PROCESS_SYNCHRONIZE = 0x00100000
WAIT_TIMEOUT = 0x00000102


def eprint(*args):
    print(*args, file=sys.stderr, flush=True)


def purge_before_write(path):
    """write_guard style purge-before-write: remove target then ensure parent."""
    if os.path.exists(path):
        try:
            os.remove(path)
        except IsADirectoryError:
            import shutil
            shutil.rmtree(path, ignore_errors=True)
    parent = os.path.dirname(path)
    if parent:
        os.makedirs(parent, exist_ok=True)
    return path


def atomic_write_bytes(path, data, retries=5):
    """Write bytes via unique tmp + os.replace, 5 retries on AV/IO races."""
    purge_before_write(path)
    last = None
    for attempt in range(retries):
        try:
            tmp = os.path.join(os.path.dirname(path),
                               ".tmp_%d_%s" % (os.getpid(), time.time_ns()))
            with open(tmp, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, path)
            return path
        except Exception as exc:  # AV scanners / handle locks
            last = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError("atomic_write_bytes failed for %s: %s" % (path, last))


def atomic_write_json(path, obj, retries=5):
    return atomic_write_bytes(path, json.dumps(obj, indent=2).encode("utf-8"), retries)


def sha256_file(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def owner_alive(pid):
    """True if process `pid` is alive (Windows OpenProcess SYNCHRONIZE)."""
    if pid is None or pid <= 0:
        return False
    try:
        k32 = ctypes.windll.kernel32
        h = k32.OpenProcess(PROCESS_SYNCHRONIZE, 0, int(pid))
        if not h:
            return False
        try:
            return k32.WaitForSingleObject(h, 0) == WAIT_TIMEOUT
        finally:
            k32.CloseHandle(h)
    except Exception:
        return True  # conservative: treat as alive on probe failure


def make_lock(lock_dir, name="owner"):
    """Single-instance lock. Returns True if acquired, False if a live owner
    exists. Stale locks (dead owner) are renamed aside, never deleted."""
    os.makedirs(os.path.dirname(lock_dir), exist_ok=True)
    if os.path.exists(lock_dir):
        pid_path = os.path.join(lock_dir, name + ".pid")
        pid = None
        try:
            with open(pid_path) as f:
                pid = int(f.read().strip())
        except Exception:
            pid = None
        if owner_alive(pid):
            return False
        stale = lock_dir.rstrip("/\\") + ".stale_%d" % time.time_ns()
        try:
            os.rename(lock_dir, stale)
            eprint("[lock] stale lock (owner=%s) renamed -> %s" % (pid, stale))
        except OSError:
            return False  # lost the race; treat as live owner
    os.makedirs(lock_dir, exist_ok=True)
    atomic_write_bytes(os.path.join(lock_dir, name + ".pid"),
                       str(os.getpid()).encode("ascii"))
    return True


def ensure_dirs():
    for d in (DATA_DIR, RESULTS_DIR, SPLITS_DIR, EMB_DIR, PREDS_DIR, LOGS_DIR, GPUQ_DIR):
        os.makedirs(d, exist_ok=True)
