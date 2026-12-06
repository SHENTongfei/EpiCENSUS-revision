"""extract_external_embeds.py -- external-set three-tower embedder (GPU, gpuq).

Ext-module rebuild (2026-09-10), structure inherited 1:1 from
extract_peds_embeds.py (R1, chief-commander rebuild).  Main-chain
embeddings/ are NEVER touched: outputs go to
embeddings_external/{set}/{tower}/chunk_*.npy + per-set assembly.

External sets (memory-ledger contract, task #21/#23 lineage):
  vrc7k     7,226 seqs, len 14-56, batch 64
  pv2t     15,000 seqs, len 64 (uniform), batch 64
  phagescan 48,128 tiles, len 168, batch 24
            RAW TILE COMPOSITE semantics: each 168-aa record is a
            3x56 cyclic tile complex, NOT a single peptide -- extracted
            as-is (external_eval_protocol_draft v2 section 6 item 7).
Frozen-pipeline discipline: same towers/order/pooling as the main chain so
the frozen classifier consumes identically-shaped features (mean 5,248 /
meanmax 10,496 after tower concat).

Inherited defenses (identical code paths to R1):
  SIR-9 F1 mp-subprocess heartbeat (GIL-immune), SCHEDULER_LOG_DIR env
  contract first (P0-3); F2 progress-bound heartbeat (loading exempt
  3600 s, run stall >900 s -> heartbeat stops, watchdog backstops);
  F3 ctypes OpenProcess(SYNCHRONIZE) fail-dead orphan self-destruct.
  detach().cpu().numpy() on every tensor -> numpy boundary.
  Single-instance lock (stale renamed aside, never deleted).
  SIR-4 chunk-idempotent resume, str-keyed manifest + sha256.
  5-retry unique-tmp atomic writes.  Dual mean||max pooling [N, 2*dim].
  esm2 fp16 + last_hidden_state only (no output_hidden_states, no
  pooler_output); esmc/esm3 masks strip BOS/EOS (P0-2); esm3 residue
  embeddings L2-normalized before pooling (raw std~253).
  SIR-0 gate (SCHEDULER_TASK_ID / --chain-local / EPIPREV_CHAIN_LOCAL).
  esm_local_roots.install(strict=True) + HF_HUB_OFFLINE=1 (runtime guard).
"""
import os
import sys
import gc
import json
import time
import argparse
import io
import hashlib

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _runtime_guard as rg  # noqa: E402

import multiprocessing as mp  # noqa: E402

ESM2_3B_PATH = "C:/PLM/models/esm2_3B"
ESM3_ROOT = "C:/PLM/models/esm3_sm"   # real on-disk root (AUDIT-EXT P0-1;
                                      # aligned with R1 extract_peds_embeds)
ESMC_NAME = "ESMC_600M_202412"
ESM3_NAME = "ESM3_sm_open_v0"

TOWERS = {
    "esm2_3B": {"dim": 2560, "path": ESM2_3B_PATH},
    "esmc_600m": {"dim": 1152, "name": ESMC_NAME},
    "esm3_sm": {"dim": 1536, "name": ESM3_NAME},
}
TOWER_ORDER = ("esm2_3B", "esmc_600m", "esm3_sm")

# --set registry: exact count / length contract / batch / resume chunking
DATASETS = {
    "vrc7k":     {"n": 7226,  "len_range": (14, 56),  "batch": 64,
                  "chunk": 1000},
    "pv2t":      {"n": 15000, "len_range": (64, 64),  "batch": 64,
                  "chunk": 1500},
    "phagescan": {"n": 48128, "len_range": (168, 168), "batch": 24,
                  "chunk": 2000},
}

HEARTBEAT_PERIOD_S = 30
LOADING_EXEMPT_S = 3600
RUN_STALL_LIMIT_S = 900

STD_AA = set("ACDEFGHIKLMNPQRSTVWY")
MEAN_DIM_EXPECT = 5248            # 2560 + 1152 + 1536
MEANMAX_DIM_EXPECT = 10496


def _install_esm_local_roots_strict():
    """Hard requirement: local model roots only, strict=True."""
    import esm_local_roots
    esm_local_roots.install(strict=True)


def sir0_gate(allow_local=False):
    """SIR-0: refuse to run outside the gpuq scheduler unless the run is
    explicitly chained locally (scheduler injects SCHEDULER_TASK_ID)."""
    if os.environ.get("SCHEDULER_TASK_ID"):
        return
    if allow_local or os.environ.get("EPIPREV_CHAIN_LOCAL") == "1":
        return
    print("[sir-0] refusing to run outside gpuq scheduler (set "
          "SCHEDULER_TASK_ID or pass --chain-local)", flush=True)
    sys.exit(3)


# ------------------------------------------------------------------ fasta ---

def parse_fasta(path):
    """Minimal fasta parser -> [(id, seq), ...] uppercased, order kept."""
    rows = []
    cur_id, cur_seq = None, []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith(">"):
                if cur_id is not None:
                    rows.append((cur_id, "".join(cur_seq)))
                cur_id = line[1:].split()[0]
                cur_seq = []
            else:
                cur_seq.append(line.upper())
    if cur_id is not None:
        rows.append((cur_id, "".join(cur_seq)))
    return rows


def assert_fasta(records, cfg):
    """External-set contract: exact count / unique ids / length range /
    standard AA only.  Order is preserved (downstream maps by id)."""
    if len(records) != cfg["n"]:
        raise RuntimeError("fasta rows %d != expected %d"
                           % (len(records), cfg["n"]))
    ids = [r[0] for r in records]
    if len(set(ids)) != len(ids):
        raise RuntimeError("duplicate ids in external fasta")
    lo, hi = cfg["len_range"]
    lens = [len(s) for _, s in records]
    bad_len = [(i, l) for i, l in zip(ids, lens) if not (lo <= l <= hi)]
    if bad_len:
        raise RuntimeError("length contract violated for %d ids (range "
                           "[%d,%d]), first: %s" % (len(bad_len), lo, hi,
                                                    bad_len[0]))
    bad = sorted({c for _, s in records for c in s if c not in STD_AA})
    if bad:
        raise RuntimeError("non-standard amino acids present: %s" % bad)


# --------------------------------------------------------------- heartbeat ---

def _heartbeat_worker(hb_path, progress_path, parent_pid):
    """F1+F2+F3 in one subprocess: GIL-immune heartbeat with orphan
    fail-dead self-destruct and progress-stall backstop."""
    import ctypes
    PROCESS_SYNCHRONIZE = 0x00100000
    WAIT_TIMEOUT = 0x00000102
    k32 = ctypes.windll.kernel32
    n = 0
    while True:
        # F3: parent alive?  fail-dead: 0/NULL handle == parent gone.
        h = k32.OpenProcess(PROCESS_SYNCHRONIZE, 0, int(parent_pid))
        if not h:
            print("[keepalive] parent %s gone, orphan self-destruct"
                  % parent_pid, flush=True)
            return
        try:
            # Anything other than WAIT_TIMEOUT (incl. WAIT_FAILED) == dead.
            if k32.WaitForSingleObject(h, 0) != WAIT_TIMEOUT:
                print("[keepalive] parent %s gone, orphan self-destruct"
                      % parent_pid, flush=True)
                return
        finally:
            k32.CloseHandle(h)
        # F2: progress-stall backstop
        stop = False
        try:
            with open(progress_path) as f:
                prog = json.load(f)
            stall = time.time() - float(prog.get("last_advance_ts",
                                                 time.time()))
            if prog.get("phase") == "loading":
                if stall > LOADING_EXEMPT_S:
                    stop = True
            else:
                if stall > RUN_STALL_LIMIT_S:
                    stop = True
        except Exception:
            pass  # missing/corrupt progress: keep heartbeating
        if stop:
            print("[keepalive] progress stalled >limit, heartbeat stopped "
                  "for watchdog backstop", flush=True)
            return
        # F1: atomic heartbeat write + stdout alive line
        tmp = hb_path + ".tmp_%d" % os.getpid()
        with open(tmp, "w") as f:
            f.write(str(time.time()))
        os.replace(tmp, hb_path)
        n += 1
        print("[keepalive] alive %ds (subprocess)" % (n * HEARTBEAT_PERIOD_S),
              flush=True)
        time.sleep(HEARTBEAT_PERIOD_S)


def start_heartbeat(task_id):
    """P0-3: scheduler contract first -- gpuq monitors SCHEDULER_LOG_DIR."""
    log_dir = os.environ.get("SCHEDULER_LOG_DIR") or rg.LOGS_DIR
    os.makedirs(log_dir, exist_ok=True)
    hb_path = os.path.join(log_dir, "%s.heartbeat" % task_id)
    progress_path = os.path.join(log_dir, "%s.progress" % task_id)
    rg.atomic_write_bytes(progress_path, json.dumps(
        {"phase": "loading", "last_advance_ts": time.time()}).encode())
    proc = mp.Process(target=_heartbeat_worker,
                      args=(hb_path, progress_path, os.getpid()), daemon=True)
    proc.start()
    return progress_path


def advance_progress(progress_path, phase="run"):
    rg.atomic_write_bytes(progress_path, json.dumps(
        {"phase": phase, "last_advance_ts": time.time()}).encode())


# ------------------------------------------------------------------ towers ---

def _resolve_device():
    import torch
    if os.environ.get("EPIPREV_CPU") == "1":
        return torch.device("cpu")
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def load_esm2(device):
    """Transformers AutoModel path, fp16 (P0-1: fp32 2.8B ~11.2 GB OOMs;
    fp16 ~5.6 GB, legacy-validated caliber).  AutoTokenizer with
    EsmTokenizer fallback."""
    import torch
    from transformers import AutoModel, AutoTokenizer
    try:
        tok = AutoTokenizer.from_pretrained(ESM2_3B_PATH, local_files_only=True)
    except Exception:
        from transformers import EsmTokenizer
        tok = EsmTokenizer.from_file(os.path.join(ESM2_3B_PATH, "vocab.txt"))
    model = AutoModel.from_pretrained(
        ESM2_3B_PATH, local_files_only=True, torch_dtype=torch.float16)
    model = model.to(device)
    model.eval()
    return model, tok


def esm2_embed_batch(model, tok, seqs, device):
    """outputs.last_hidden_state per-residue (NEVER output_hidden_states=
    True -- stores all 36 layers; pooler_output forbidden).
    add_special_tokens=False -> attention_mask is the exact residue mask."""
    import torch
    enc = tok(seqs, return_tensors="pt", padding=True, add_special_tokens=False)
    enc = {k: v.to(device) for k, v in enc.items()}
    with torch.no_grad():
        out = model(**enc)
    res = out.last_hidden_state  # [B, L, 2560]
    if hasattr(res, "detach"):
        res = res.detach().float().cpu().numpy()  # fp16 weights -> fp32 pool
    mask = enc["attention_mask"].detach().cpu().numpy().astype(bool)
    return res, mask


def load_esmc(device):
    import esm_local_roots
    from esm.models.esmc import ESMC
    root = esm_local_roots.resolve(ESMC_NAME) or ESMC_NAME
    if not root or not os.path.isdir(root):
        raise RuntimeError("esmc local root missing: %r" % root)
    # registry name, not path (a path raises "not found in local model
    # registry"); device must be a torch.device, not str (SDK accesses
    # device.type).  Verified working 2026-09-16.
    model = ESMC.from_pretrained("esmc_600m", device=device)
    model.eval()
    return model, None


def esmc_embed_batch(model, tok, seqs, device):
    """ESM-C official entry: per-residue embeddings then pool downstream.
    P0-2: mask strips BOS/EOS special tokens.  AUDIT-EXT P0-2: the
    tokenizer-fallback path is pad-aware -- pad columns never enter the
    mask (defense in depth; length bucketing already removes padding)."""
    import torch
    tokens = None
    pad_lens = None
    try:
        from esm.sdk.api import ESMProtein
        proteins = [ESMProtein(sequence=s) for s in seqs]
        encoded = [p.encode(model.tokenizer if hasattr(model, "tokenizer")
                            else None) for p in proteins]
        import torch as _t
        tokens = _t.stack([e.sequence for e in encoded]).to(device)
    except Exception:
        tokens = None
    if tokens is None:
        tk = getattr(model, "tokenizer", None) or tok
        if tk is None:
            raise RuntimeError("ESM-C tokenization failed: no ESMProtein "
                               "path and no tokenizer fallback available")
        toks = [tk(s, add_special_tokens=True)["input_ids"] for s in seqs]
        pad_lens = [len(t) for t in toks]
        import torch as _t
        tokens = _t.nn.utils.rnn.pad_sequence(
            [_t.as_tensor(t) for t in toks], batch_first=True).to(device)
    with torch.no_grad():
        out = model(sequence_tokens=tokens)
    res = getattr(out, "embeddings", None)
    if res is None:
        res = getattr(out, "sequence_embeddings", None)
    if res is None:
        raise RuntimeError("ESM-C output carries no embeddings attribute")
    if hasattr(res, "detach"):
        res = res.detach().float().cpu().numpy()
    if pad_lens is None:
        mask = np.zeros(res.shape[:2], dtype=bool)
        mask[:, 1:-1] = True  # P0-2: strip BOS/EOS special tokens
    else:
        # pad-aware mask: real tokens only, then strip per-row BOS/EOS
        mask = np.zeros(res.shape[:2], dtype=bool)
        for r, n_tok in enumerate(pad_lens):
            mask[r, :n_tok] = True
            mask[r, 0] = False          # BOS
            mask[r, n_tok - 1] = False  # EOS
    return res, mask


def load_esm3(device):
    """AUDIT-EXT P0-1: verbatim R1-final contract -- diagnosis AND loading
    both go through esm_local_roots.resolve (the ESM3_ROOT constant is only
    the last-resort fallback)."""
    import esm_local_roots
    try:
        from esm.models.esm3 import ESM3
    except ImportError as exc:
        root = esm_local_roots.resolve(ESM3_NAME)
        if not root or not os.path.isdir(root):
            raise RuntimeError("esm SDK import failed AND esm3 local root "
                               "absent: %s" % root) from exc
        raise RuntimeError("esm SDK import failed; esm3 root present at %s "
                           "-- fix esm_local_roots or the esm package"
                           % root) from exc
    root = esm_local_roots.resolve(ESM3_NAME) or ESM3_ROOT
    if not root or not os.path.isdir(root):
        raise RuntimeError("esm3 local root missing: %r" % root)
    # registry name (not path) + torch.device object; then float32 to align
    # with ESM3.forward's internal fp32 average_plddt (bf16 weights would
    # raise "mat1 and mat2 must have the same dtype").  Verified 2026-09-16.
    model = ESM3.from_pretrained("esm3_sm_open_v1", device=device)
    model = model.float()
    model.eval()
    return model, None


def esm3_embed_batch(model, tok, seqs, device):
    """Official P5 chain: ESMProtein -> encode -> forward(sequence_tokens=)
    kwargs-only.  Residue embeddings L2-normalized (raw std~253).
    P0-2: mask strips BOS/EOS special tokens."""
    import torch
    from esm.sdk.api import ESMProtein
    tensors = []
    for s in seqs:
        p = ESMProtein(sequence=s)
        e = model.encode(p)
        tensors.append(e.sequence if hasattr(e, "sequence") else e)
    tokens = torch.stack(tensors).to(device)
    with torch.no_grad():
        out = model.forward(sequence_tokens=tokens)  # kwargs-only contract
    res = out.embeddings  # [B, L, 1536]
    if hasattr(res, "detach"):
        res = res.detach().float().cpu().numpy()
    norm = np.linalg.norm(res, axis=2, keepdims=True)
    norm[norm == 0] = 1.0
    res = res / norm
    mask = np.zeros(res.shape[:2], dtype=bool)
    mask[:, 1:-1] = True  # P0-2: strip BOS/EOS special tokens
    return res, mask


TOWER_LOADER = {
    "esm2_3B": (load_esm2, esm2_embed_batch),
    "esmc_600m": (load_esmc, esmc_embed_batch),
    "esm3_sm": (load_esm3, esm3_embed_batch),
}


# ------------------------------------------------------------ pool / io ---

def meanmax_pool(res, mask):
    """Dual-caliber pooling, one forward pass: per row concat(mean, max)
    over masked residues -> [N, 2*dim]."""
    feats = []
    for r, m in zip(res, mask):
        m2 = m[:r.shape[0]] if m.shape[0] != r.shape[0] else m
        sel = r[m2] if m2.any() else r
        feats.append(np.concatenate([sel.mean(axis=0), sel.max(axis=0)]))
    return np.stack(feats)


def write_chunk(path, arr):
    """5-retry atomic npy write: unique tmp + os.replace via rg."""
    buf = io.BytesIO()
    np.save(buf, arr)
    rg.atomic_write_bytes(path, buf.getvalue())


def _lock_dir(out_dir):
    return os.path.join(out_dir, ".extract_lock")


def acquire_extract_lock(out_dir):
    """Single instance: live owner -> yield (exit 0).  Stale locks are
    renamed aside by rg.make_lock, never deleted."""
    if not rg.make_lock(_lock_dir(out_dir), name="owner"):
        print("[extract] live extract already holds the lock, yield",
              flush=True)
        sys.exit(0)


def release_extract_lock(out_dir):
    ld = _lock_dir(out_dir)
    try:
        with open(os.path.join(ld, "owner.pid")) as f:
            mine = int(f.read().strip()) == os.getpid()
    except Exception:
        mine = False
    if mine:
        import shutil
        shutil.rmtree(ld, ignore_errors=True)


def iter_chunks(items, chunk_size):
    for i in range(0, len(items), chunk_size):
        yield i // chunk_size, items[i:i + chunk_size]


def embed_group(embed_batch_fn, model, tok, seqs, device, batch_size):
    """AUDIT-EXT P0-2: length-bucketed batching.  torch.stack requires equal
    L; vrc7k is variable-length (14-56aa) so position batching would either
    blow the stack (esm3/esmc ESMProtein path) or silently pad-contaminate
    the esmc tokenizer fallback mask.  Bucket key = exact sequence length;
    output order is preserved via index reassembly (run_tower consumes
    positionally).  Long-sequence guard kept (L>=100 halves batch)."""
    outs = [None] * len(seqs)
    buckets = {}
    for idx, s in enumerate(seqs):
        buckets.setdefault(len(s), []).append(idx)
    for L, idxs in buckets.items():
        bs = batch_size if L < 100 else max(1, batch_size // 2)
        for j in range(0, len(idxs), bs):
            grp = idxs[j:j + bs]
            res, mask = embed_batch_fn(model, tok, [seqs[i] for i in grp],
                                       device)
            pooled = meanmax_pool(res, mask)
            for k, i in enumerate(grp):
                outs[i] = pooled[k]
    return np.stack(outs)


def _make_dry_embed(dim):
    """Deterministic dry mock (no model): per-residue [L, dim], seq-hash
    offset.  Module-level so CPU smoke can exercise the real embed_group
    bucketing path (AUDIT-EXT P0-2 regression)."""
    def embed_fn(m, t, seqs, dev, _dim=dim):
        Lmax = max(len(s) for s in seqs)
        res = np.zeros((len(seqs), Lmax, _dim), dtype=np.float32)
        for i, s in enumerate(seqs):
            v = (np.arange(len(s), dtype=np.float32)[:, None] *
                 np.linspace(1.0, 2.0, _dim,
                             dtype=np.float32)[None, :]) % 7
            res[i, :len(s)] = v + (abs(hash(s)) % 3)
        mask = np.zeros((len(seqs), Lmax), dtype=bool)
        mask[:, 1:-1] = True  # match the real BOS/EOS caliber
        return res, mask
    return embed_fn


# ------------------------------------------------------------- run_tower ---

def run_tower(tower, records, out_dir, chunk_size, task_id, batch_size,
              dry=False):
    """Extract one tower over records [(id, seq), ...].
    SIR-4 resume: chunk-idempotent via str-keyed manifest + sha256."""
    model = tok = None
    dim2 = TOWERS[tower]["dim"] * 2
    tdir = os.path.join(out_dir, tower)
    os.makedirs(tdir, exist_ok=True)
    manifest_path = os.path.join(tdir, "manifest.json")
    manifest = {}
    if os.path.exists(manifest_path):
        with open(manifest_path) as f:
            manifest = json.load(f)

    progress_path = start_heartbeat(task_id)
    acquire_extract_lock(out_dir)
    try:
        _install_esm_local_roots_strict()
        device = _resolve_device()
        print("[extract] tower=%s device=%s n=%d chunk=%d batch=%d"
              % (tower, device, len(records), chunk_size, batch_size),
              flush=True)

        if not dry:
            loader, embed_fn = TOWER_LOADER[tower]
            model, tok = loader(device)
        else:
            model = tok = None
            embed_fn = _make_dry_embed(TOWERS[tower]["dim"])
        advance_progress(progress_path, phase="run")

        done = skipped = 0
        for ci, chunk in iter_chunks(records, chunk_size):
            key = str(ci)  # JSON round-trip turns int keys into strings
            fpath = os.path.join(tdir, "chunk_%03d.npy" % ci)
            if key in manifest and os.path.exists(fpath) and \
                    rg.sha256_file(fpath) == manifest[key]["sha256"]:
                skipped += 1
                continue
            ids = [r[0] for r in chunk]
            seqs = [r[1] for r in chunk]
            if dry:
                res, mask = embed_fn(None, None, seqs, None)
                feats = meanmax_pool(res, mask).astype(np.float32)
            else:
                feats = embed_group(embed_fn, model, tok, seqs, device,
                                    batch_size)
            assert feats.shape == (len(seqs), dim2), \
                "pooling shape %s != (%d, %d)" % (feats.shape, len(seqs), dim2)
            write_chunk(fpath, feats)
            manifest[key] = {"file": os.path.basename(fpath),
                             "sha256": rg.sha256_file(fpath),
                             "rows": int(len(seqs)),
                             "ids": ids}
            rg.atomic_write_json(manifest_path, manifest)
            advance_progress(progress_path, phase="run")
            done += 1
            print("[extract] %s chunk %d done (%d rows)"
                  % (tower, ci, len(seqs)), flush=True)
        print("[extract] tower=%s DONE new=%d skipped=%d"
              % (tower, done, skipped), flush=True)
    finally:
        release_extract_lock(out_dir)
        model = tok = None  # drop refs so empty_cache actually frees
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass


# --------------------------------------------------------------- assemble ---

def assemble_final(out_dir, progress_path=None):
    """Per-set final artifacts, tower order == frozen-pipeline order:
    concat_mean.npy    [N, 5248]   (per-tower mean-half slices, concat)
    concat_meanmax.npy [N, 10496]  (per-tower mean||max, concat)
    emb_ids.txt        one id per line, chunk order
    manifest.json      global assembly manifest (dims/sha256/counts)
    Id order across towers is verified strictly identical."""
    mats, ids, info = [], None, {}
    for tower in TOWER_ORDER:
        tdir = os.path.join(out_dir, tower)
        with open(os.path.join(tdir, "manifest.json")) as f:
            manifest = json.load(f)
        chunks = sorted(manifest.items(), key=lambda kv: int(kv[0]))
        arrs, t_ids = [], []
        for _, e in chunks:
            arrs.append(np.load(os.path.join(tdir, e["file"])))
            t_ids.extend(e["ids"])
        X = np.concatenate(arrs, axis=0).astype(np.float32)
        if ids is None:
            ids = t_ids
        elif ids != t_ids:
            raise RuntimeError("tower id order mismatch: %s" % tower)
        mats.append(X)
        info[tower] = {"n_chunks": len(chunks), "rows": int(X.shape[0]),
                       "dim2": int(X.shape[1])}
    mean = np.concatenate([m[:, :m.shape[1] // 2] for m in mats], axis=1)
    meanmax = np.concatenate(mats, axis=1)
    assert meanmax.shape[1] == MEANMAX_DIM_EXPECT, \
        "meanmax concat %d != %d" % (meanmax.shape[1], MEANMAX_DIM_EXPECT)
    assert mean.shape[1] == MEAN_DIM_EXPECT, \
        "mean concat %d != %d" % (mean.shape[1], MEAN_DIM_EXPECT)

    if progress_path is not None:
        advance_progress(progress_path, phase="assemble")
    for name, arr in (("concat_mean.npy", mean),
                      ("concat_meanmax.npy", meanmax)):
        buf = io.BytesIO()
        np.save(buf, arr)
        rg.atomic_write_bytes(os.path.join(out_dir, name), buf.getvalue())
    rg.atomic_write_bytes(
        os.path.join(out_dir, "emb_ids.txt"),
        ("\n".join(ids) + "\n").encode("utf-8"))
    global_manifest = {
        "towers": info,
        "n": int(meanmax.shape[0]),
        "mean_dim": MEAN_DIM_EXPECT,
        "meanmax_dim": MEANMAX_DIM_EXPECT,
        "tower_order": list(TOWER_ORDER),
        "concat_mean_sha256": hashlib.sha256(mean.tobytes()).hexdigest(),
        "concat_meanmax_sha256": hashlib.sha256(meanmax.tobytes()).hexdigest(),
        "assembled_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    rg.atomic_write_json(os.path.join(out_dir, "manifest.json"),
                         global_manifest)
    print("[extract] ASSEMBLE DONE mean=%s meanmax=%s ids=%d"
          % (list(mean.shape), list(meanmax.shape), len(ids)), flush=True)


# ------------------------------------------------------------------ smokes ---

def gpu_smoke():
    """Real-model smoke: esm2 2560 / esmc 1152 / esm3 1536.
    Per-tower: single-seq direct embed + AUDIT-EXT MINOR variable-length
    case (14aa+56aa through embed_group -- length bucketing must not
    reorder or blow torch.stack).  Per-tower del+empty_cache inside the
    holding scope."""
    device = _resolve_device()
    seq = "AAAAAKKKKLLLL"
    var_seqs = ["AAAAAKKKKLLLL", "A" * 56]  # 14aa + 56aa: two buckets
    for tower in TOWER_ORDER:
        loader, embed_fn = TOWER_LOADER[tower]
        model, tok = loader(device)
        res, mask = embed_fn(model, tok, [seq], device)
        pooled = meanmax_pool(res, mask)
        assert pooled.shape == (1, TOWERS[tower]["dim"] * 2), \
            "%s pooled %s" % (tower, pooled.shape)
        assert np.isfinite(pooled).all(), "%s non-finite" % tower
        var = embed_group(embed_fn, model, tok, var_seqs, device,
                          batch_size=2)
        assert var.shape == (2, TOWERS[tower]["dim"] * 2), \
            "%s varlen %s" % (tower, var.shape)
        assert np.isfinite(var).all(), "%s varlen non-finite" % tower
        print("[gpu-smoke] %s dim=%d PASS (varlen 14+56 PASS)"
              % (tower, pooled.shape[1]), flush=True)
        del model, tok
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass
    print("[gpu-smoke] ALL TOWERS PASS", flush=True)


def smoke():
    """Synthetic CPU smoke (no models, dry mocks), ALL three towers x2 runs
    (second must skip all) + per-set assembly shape/ids asserts + fasta
    contract asserts against a synthetic fasta."""
    import shutil
    os.environ["EPIPREV_CPU"] = "1"  # smoke discipline: CPU only, never GPU
    base = os.path.join(rg.DATA_DIR, "embeddings_external", "_smoke_tmp")
    shutil.rmtree(base, ignore_errors=True)
    out_dir = os.path.join(base, "smoke_ext")
    os.makedirs(out_dir, exist_ok=True)
    n = 12  # 12 seqs -> 2 chunks at chunk_size=10 (tail 2)
    rng = np.random.RandomState(4)
    aas = "ACDEFGHIKLMNPQRSTVWY"
    recs = [("id%04d" % i, "".join(rng.choice(list(aas), 15)))
            for i in range(n)]
    # fasta contract path: synthetic cfg matching the records
    assert_fasta(recs, {"n": n, "len_range": (14, 56)})
    try:
        assert_fasta(recs[:-1], {"n": n, "len_range": (14, 56)})
        raise AssertionError("count assert did not fire")
    except RuntimeError:
        pass
    try:
        assert_fasta([("x", "ACDEFGHIKLMNPQX")], {"n": 1,
                                                  "len_range": (14, 56)})
        raise AssertionError("non-standard AA assert did not fire")
    except RuntimeError:
        pass
    task_id = "smoke_ext_%d" % os.getpid()
    import contextlib
    for tower in TOWER_ORDER:
        run_tower(tower, recs, out_dir, chunk_size=10, task_id=task_id,
                  batch_size=8, dry=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            run_tower(tower, recs, out_dir, chunk_size=10, task_id=task_id,
                      batch_size=8, dry=True)  # resume pass: must skip all
        assert "skipped=2" in buf.getvalue(), \
            "%s resume did not skip: %s" % (tower, buf.getvalue()[-300:])
        with open(os.path.join(out_dir, tower, "manifest.json")) as f:
            man = json.load(f)
        assert len(man) == 2, "%s manifest chunks %d" % (tower, len(man))
    # AUDIT-EXT P0-2 regression: embed_group length bucketing must preserve
    # input order across mixed lengths (15/56/15/14 -> three buckets).
    mixed = [recs[0][1], "A" * 56, recs[3][1], "K" * 14]
    for tower in TOWER_ORDER:
        mock = _make_dry_embed(TOWERS[tower]["dim"])
        got = embed_group(mock, None, None, mixed, None, batch_size=4)
        exp = np.stack([meanmax_pool(*mock(None, None, [s], None))[0]
                        for s in mixed])
        assert got.shape == exp.shape and np.array_equal(got, exp), \
            "%s embed_group bucket order mismatch" % tower
    assemble_final(out_dir)
    m = np.load(os.path.join(out_dir, "concat_mean.npy"))
    mm = np.load(os.path.join(out_dir, "concat_meanmax.npy"))
    assert m.shape == (n, MEAN_DIM_EXPECT), m.shape
    assert mm.shape == (n, MEANMAX_DIM_EXPECT), mm.shape
    with open(os.path.join(out_dir, "emb_ids.txt")) as f:
        got = [ln.strip() for ln in f if ln.strip()]
    assert got == [r[0] for r in recs], "emb_ids mismatch"
    shutil.rmtree(base, ignore_errors=True)
    print("[smoke] CPU SMOKE ALL PASS", flush=True)


# ------------------------------------------------------------------- main ---

def main():
    ap = argparse.ArgumentParser(
        description="External-set three-tower embedding extraction (gpuq)")
    ap.add_argument("--set", default=None,
                    help="vrc7k | pv2t | phagescan (required for real "
                         "runs; --smoke/--gpu-smoke don't need it)")
    ap.add_argument("--fasta", default=None,
                    help="per-set fasta; default "
                         "data/external/{set}/{set}.fasta")
    ap.add_argument("--out-dir", default=None,
                    help="default data/embeddings_external/{set}")
    ap.add_argument("--chunk-size", type=int, default=None,
                    help="resume granularity; per-set default")
    ap.add_argument("--smoke", action="store_true",
                    help="synthetic CPU smoke, no models, no GPU")
    ap.add_argument("--gpu-smoke", action="store_true",
                    help="single-sequence real-model smoke on GPU")
    ap.add_argument("--chain-local", action="store_true",
                    help="SIR-0 override: allow run outside gpuq")
    args = ap.parse_args()

    rg.ensure_dirs()
    if args.smoke:
        # CPU synthetic smoke: no GPU touch, SIR-0 (GPU discipline) N/A
        smoke()
        return
    sir0_gate(args.chain_local)
    if args.gpu_smoke:
        _install_esm_local_roots_strict()
        gpu_smoke()
        return

    if args.set not in DATASETS:
        raise SystemExit("--set is required for real runs; must be one of "
                         "%s, got %r" % (sorted(DATASETS), args.set))
    cfg = DATASETS[args.set]
    fasta = args.fasta or os.path.join(rg.DATA_DIR, "external", args.set,
                                       "%s.fasta" % args.set)
    out_dir = args.out_dir or os.path.join(rg.DATA_DIR, "embeddings_external",
                                           args.set)
    chunk_size = args.chunk_size or cfg["chunk"]
    records = parse_fasta(fasta)
    assert_fasta(records, cfg)
    os.makedirs(out_dir, exist_ok=True)
    task_id = os.environ.get("SCHEDULER_TASK_ID",
                             "ext_local_%s_%d" % (args.set, os.getpid()))
    for t in TOWER_ORDER:
        run_tower(t, records, out_dir, chunk_size, task_id, cfg["batch"])
    assemble_final(out_dir)
    print("[extract] SET %s COMPLETE (%d seqs)" % (args.set, len(records)),
          flush=True)


if __name__ == "__main__":
    mp.freeze_support()
    main()
