"""extract_peds_embeds.py -- three-tower embedding extraction (GPU, gpuq).

SPEC §3.1 contract (REBUILD_SPEC.md is the single source of truth):
- Tower order: esm2_3B -> esmc_600m -> esm3_sm.
  * esm2_3B  (C:/PLM/models/esm2_3B, 2560-d): Transformers AutoModel,
    AutoTokenizer with EsmTokenizer fallback.  pooling source is
    outputs.last_hidden_state (== hidden_states[-1]);  passing
    output_hidden_states=True is FORBIDDEN (it materializes all 36 layers
    and wastes VRAM); pooler_output FORBIDDEN.  Loaded in fp16 (P0-1).
  * esmc_600m (ESMC_600M_202412, 1152-d): official esm.sdk entry,
    ESMProtein -> encode -> sequence_tokens forward; per-residue
    embeddings pooled downstream.  BOS/EOS stripped from the mask (P0-2).
  * esm3_sm (ESM3_sm_open_v0, 1536-d): official P5 chain
    ESMProtein -> encode -> forward(sequence_tokens=) kwargs-only.
    Residue embeddings are L2-NORMALIZED before pooling (raw std~253 is
    an unnormalized feature).  BOS/EOS stripped from the mask (P0-2).
- batch_size=256 (all 15mers same length); long-sequence guard halves it.
- Dual pooling per chunk: mean||max -> [N, 2*dim], one forward pass.
  meanmax is the primary caliber; mean = first-half column slice.
  Tower-concat: mean 5,248-d / meanmax 10,496-d (exact, anchor table).
- SIR-9 anti-stall, three defenses:
  F1 heartbeat written by an independent mp subprocess ({log_dir}/
  {task_id}.heartbeat, GIL-immune);
  F2 progress bound to heartbeat ({task_id}.progress; loading phase
  exempt 3600 s, run phase >900 s stops the heartbeat so the watchdog
  backstops; assemble phase touches progress too);
  F3 ctypes OpenProcess(SYNCHRONIZE) parent-death self-destruct, must be
  fail-dead: OpenProcess returning 0 / NULL handle is treated as dead;
  any WaitForSingleObject result other than WAIT_TIMEOUT is treated as
  parent death (guards the orphan-heartbeat-forever bug).
  Heartbeat dir honours the scheduler contract: SCHEDULER_LOG_DIR env
  override first, rg.LOGS_DIR fallback (P0-3).
- embed_fn outputs: if hasattr(out, "detach"): out.detach().cpu().numpy().
- Single-instance lock (stale locks renamed aside, never deleted) +
  SIR-4 resume: chunk-idempotent, manifest stores sha256 per chunk
  (str keys, JSON round-trip safe) + 5-retry atomic writes with unique
  tmp + os.replace.
- Final artifacts (P0-4): three-tower concat matrices
  concat_mean.npy [3433, 5248] / concat_meanmax.npy [3433, 10496],
  emb_ids.txt, global manifest.json -- assembled after all towers.
- 3,433 unique peptides, chunk_size=105 -> 33 chunks (32 full + tail 73);
  single-sequence GPU smoke (--gpu-smoke) before the full run.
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
ESM3_ROOT = "C:/PLM/models/esm3_sm"   # real on-disk root (probed 2026-09-10)
ESMC_NAME = "ESMC_600M_202412"
ESM3_NAME = "ESM3_sm_open_v0"

TOWERS = {
    "esm2_3B": {"dim": 2560, "path": ESM2_3B_PATH},
    "esmc_600m": {"dim": 1152, "name": ESMC_NAME},
    "esm3_sm": {"dim": 1536, "name": ESM3_NAME},
}
TOWER_ORDER = ("esm2_3B", "esmc_600m", "esm3_sm")  # trigger/fusion order

BATCH_SIZE = 256
CHUNK_SIZE_DEFAULT = 105          # 3,433 unique -> 33 chunks (32 full + tail 73)
HEARTBEAT_PERIOD_S = 30
LOADING_EXEMPT_S = 3600
RUN_STALL_LIMIT_S = 900

STD_AA = set("ACDEFGHIKLMNPQRSTVWY")
N_UNIQUE_EXPECT = 3433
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


def assert_fasta(records, expect_unique=N_UNIQUE_EXPECT):
    """Deterministic-fasta triple assert: row count / sorted ids / AA set."""
    if len(records) != expect_unique:
        raise RuntimeError("fasta unique rows %d != %d"
                           % (len(records), expect_unique))
    ids = [r[0] for r in records]
    if ids != sorted(ids):
        raise RuntimeError("fasta ids not sorted (determinism guard)")
    bad = sorted({c for _, s in records for c in s if c not in STD_AA})
    if bad:
        raise RuntimeError("non-standard amino acids present: %s" % bad)


# --------------------------------------------------------------- heartbeat ---

def _heartbeat_worker(hb_path, progress_path, parent_pid):
    """F1+F2+F3 in one subprocess: GIL-immune heartbeat with orphan
    self-destruct and progress-stall backstop."""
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
    """Transformers AutoModel path, fp16 (P0-1: fp32 2.8B ~11.2 GB OOMs
    beside the PGPR neighbour; fp16 ~5.6 GB, legacy-validated caliber).
    AutoTokenizer with EsmTokenizer fallback."""
    import torch
    from transformers import AutoModel, AutoTokenizer
    try:
        tok = AutoTokenizer.from_pretrained(ESM2_3B_PATH, local_files_only=True)
    except Exception:
        from transformers import EsmTokenizer
        tok = EsmTokenizer.from_file(os.path.join(ESM2_3B_PATH, "vocab.txt"))
    load_kwargs = dict(local_files_only=True, torch_dtype=torch.float16)

    def _load_tier0b():
        """tier0b (lead 2026-09-10 24:05): build fp16 on CPU from config,
        stream the .bin shards per-key CPU->CPU, then a single .to(device).
        Avoids fp32-first OOM, meta-copy segfault, GPU-side init OOM.
        Kept only as a fallback; the .bin mmap torch.load path is the
        ignite9 segfault site under torch 2.11/Windows."""
        import glob as _glob
        from transformers import AutoConfig
        config = AutoConfig.from_pretrained(ESM2_3B_PATH,
                                            local_files_only=True)
        _m = AutoModel.from_config(config, torch_dtype=torch.float16)
        shard_files = sorted(_glob.glob(
            os.path.join(ESM2_3B_PATH, "pytorch_model*.bin")))
        if not shard_files:
            raise RuntimeError("no pytorch_model*.bin shards under %s"
                               % ESM2_3B_PATH)
        param_sd = _m.state_dict()
        seen = set()

        # ignite8 fix (lead 2026-09-10 15:5x): the .bin shards were saved
        # from EsmForMaskedLM -- keys carry the "esm." base_model_prefix
        # (esm.embeddings.*, esm.encoder.layer.*, esm.pooler.*, plus
        # lm_head.* which AutoModel has no counterpart for).  AutoModel
        # builds a bare EsmModel whose state_dict keys are UNPREFIXED
        # (embeddings.*, encoder.layer.*).  Map before copy.
        def _map_key(k):
            if k.startswith("esm.") and k[4:] in param_sd:
                return k[4:]
            if k in param_sd:
                return k
            return None

        for _f in shard_files:
            part = torch.load(_f, map_location="cpu", mmap=True,
                              weights_only=True)
            for k in list(part.keys()):
                mk = _map_key(k)
                if mk is not None:
                    param_sd[mk].copy_(part[k])
                    seen.add(mk)
                del part[k]
            del part
        missing = [k for k in param_sd if k not in seen]
        bad_missing = [k for k in missing
                       if ".pooler." not in k and "position_ids" not in k]
        if bad_missing:
            raise RuntimeError("esm2 tier0 load: non-pooler params missing: "
                               "%r" % bad_missing[:8])
        print("[load_esm2] tier0b CPU-stream OK (%d params, %d "
              "pooler-init keys)" % (len(seen), len(missing)), flush=True)
        return _m

    # tier0c (2026-09-16): prefer the on-disk model.safetensors (converted
    # 09-10) via from_pretrained -- it loads stably under torch 2.11/Windows,
    # whereas the .bin mmap torch.load path below segfaults (ignite9).
    # pooler.* random-init is expected (unused; we consume last_hidden_state
    # only), and lm_head is ignored by EsmModel.
    try:
        model = AutoModel.from_pretrained(ESM2_3B_PATH,
                                          use_safetensors=True,
                                          **load_kwargs)
        print("[load_esm2] tier0c safetensors from_pretrained OK",
              flush=True)
    except Exception as _tier0_exc:
        print("[load_esm2] tier0c failed (%r) -> tier0b .bin stream"
              % (_tier0_exc,), flush=True)
        model = None
    if model is None:
        try:
            model = _load_tier0b()
        except Exception as _tier0b_exc:
            import traceback as _tb
            print("[load_esm2] tier0b failed: %r" % (_tier0b_exc,),
                  flush=True)
            _tb.print_exc()
            # tier 2 fallback: meta-device init, CPU-side load (low commit
            # but watch the segfault above); tier 3 = plain load.
            try:
                model = AutoModel.from_pretrained(
                    ESM2_3B_PATH, low_cpu_mem_usage=True, **load_kwargs)
            except Exception:
                model = AutoModel.from_pretrained(ESM2_3B_PATH, **load_kwargs)
    model = model.to(device)
    model.eval()
    return model, tok


def esm2_embed_batch(model, tok, seqs, device):
    """outputs.last_hidden_state per-residue (red line a: NEVER pass
    output_hidden_states=True -- it stores all 36 layers; pooler_output
    forbidden).  add_special_tokens=False -> attention_mask is the exact
    residue mask, no BOS/EOS to strip."""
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
    # GPU-smoke L0 fix (2026-09-10): ESMC.from_pretrained takes a REGISTRY
    # name (esm.pretrained.LOCAL_MODEL_REGISTRY key), NOT a filesystem path
    # -- a path raises "not found in local model registry".  The
    # sitecustomize DSR patch reroutes data_root("esmc-600") to the local HF
    # snapshot; esm_local_roots keeps the on-disk existence audit.
    root = esm_local_roots.resolve(ESMC_NAME)
    if not root or not os.path.isdir(root):
        raise RuntimeError("esmc local root missing: %r" % root)
    model = ESMC.from_pretrained("esmc_600m", device=device)
    model.eval()
    return model, None


def esmc_embed_batch(model, tok, seqs, device):
    """ESM-C official entry: per-residue embeddings then pool downstream.
    P0-2: mask strips BOS/EOS (legacy residue caliber res[:, 1:-1])."""
    import torch
    tokens = None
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
        # P1-1 fallback: direct tokenizer -> padded token ids
        # (legacy-validated path when ESMProtein.encode is unavailable).
        tk = getattr(model, "tokenizer", None) or tok
        if tk is None:
            raise RuntimeError("ESM-C tokenization failed: no ESMProtein "
                               "path and no tokenizer fallback available")
        toks = [tk(s, add_special_tokens=True)["input_ids"] for s in seqs]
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
    mask = np.zeros(res.shape[:2], dtype=bool)
    mask[:, 1:-1] = True  # P0-2: strip BOS/EOS special tokens
    return res, mask


def load_esm3(device):
    import esm_local_roots
    try:
        from esm.models.esm3 import ESM3
    except ImportError as exc:
        # P1-2: diagnose against the resolved esm3 root, not esm2's dir.
        root = esm_local_roots.resolve(ESM3_NAME)
        if not root or not os.path.isdir(root):
            raise RuntimeError("esm SDK import failed AND esm3 local root "
                               "absent: %s" % root) from exc
        raise RuntimeError("esm SDK import failed; esm3 root present at %s "
                           "-- fix esm_local_roots or the esm package"
                           % root) from exc
    root = esm_local_roots.resolve(ESM3_NAME)
    if not root or not os.path.isdir(root):
        raise RuntimeError("esm3 local root missing: %r" % root)
    # GPU-smoke L0 fix (2026-09-10): registry name, not path (see load_esmc).
    # ESM3_OPEN_SMALL = "esm3_sm_open_v1"; its builder loads
    # data_root("esm3")/data/weights/esm3_sm_open_v1.pth, which the
    # sitecustomize DSR patch reroutes to C:/PLM/models/esm3_sm.
    model = ESM3.from_pretrained("esm3_sm_open_v1", device=device)
    # P0 (2026-09-16): from_pretrained returns bf16 weights but ESM3.forward
    # creates average_plddt as float32 internally -> mat1/mat2 dtype
    # mismatch (Float vs BFloat16) on the plddt_projection linear.  Casting
    # the model to float32 aligns weights with the fp32 internal tensors;
    # VRAM is acceptable (esm3_sm ~2.8GB bf16 -> ~5.6GB fp32) because towers
    # are processed and freed sequentially.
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
    """Batch with long-sequence guard (L>=100 -> halve batch)."""
    outs = []
    i = 0
    while i < len(seqs):
        bs = batch_size if max(len(s) for s in seqs[i:i + batch_size]) < 100 \
            else max(1, batch_size // 2)
        group = seqs[i:i + bs]
        res, mask = embed_batch_fn(model, tok, group, device)
        outs.append(meanmax_pool(res, mask))
        i += bs
    return np.concatenate(outs)


# ------------------------------------------------------------- run_tower ---

def run_tower(tower, records, out_dir, chunk_size, task_id, dry=False):
    """Extract one tower over unique records [(id, seq), ...].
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
        print("[extract] tower=%s device=%s n_unique=%d chunk=%d"
              % (tower, device, len(records), chunk_size), flush=True)

        if not dry:
            loader, embed_fn = TOWER_LOADER[tower]
            model, tok = loader(device)
        else:
            model = tok = None
            mock_dim = TOWERS[tower]["dim"]

            def embed_fn(m, t, seqs, dev, _dim=mock_dim):
                # deterministic mock: per-residue [L, dim], id-hash offset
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
                                    BATCH_SIZE)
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
        model = tok = None  # P2: drop refs so empty_cache actually frees
        gc.collect()
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            pass


# --------------------------------------------------- assemble (P0-4) ---

def assemble_final(out_dir, progress_path=None):
    """P0-4 / SPEC §3.1 final artifacts, tower order == trigger order:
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
    # row count: towers already verified id-identical; the 3,433 total is
    # asserted on the real fasta path by assert_fasta() in main().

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
        "n_unique": int(meanmax.shape[0]),
        "mean_dim": MEAN_DIM_EXPECT,
        "meanmax_dim": MEANMAX_DIM_EXPECT,
        "tower_order": list(TOWER_ORDER),
        "dtype": "float32",
        "dtype_note": "compute fp16 (VRAM guard) / storage fp32 dual-track; "
                      "no bitwise alignment with legacy fp16 artifacts "
                      "required (lead ruling 2026-09-10)",
        "concat_mean_sha256": hashlib.sha256(mean.tobytes()).hexdigest(),
        "concat_meanmax_sha256": hashlib.sha256(meanmax.tobytes()).hexdigest(),
        "assembled_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    }
    rg.atomic_write_json(os.path.join(out_dir, "manifest.json"),
                         global_manifest)
    print("[extract] ASSEMBLE DONE mean=%s meanmax=%s ids=%d"
          % (list(mean.shape), list(meanmax.shape), len(ids)), flush=True)


# ---------------------------------------------------------------- smokes ---

def gpu_smoke():
    """Single-sequence real-model smoke: esm2 2560 / esmc 1152 / esm3 1536.
    Per-tower del+empty_cache inside the holding scope."""
    device = _resolve_device()
    seq = "AAAAAKKKKLLLL"
    for tower in TOWER_ORDER:
        loader, embed_fn = TOWER_LOADER[tower]
        model, tok = loader(device)
        res, mask = embed_fn(model, tok, [seq], device)
        pooled = meanmax_pool(res, mask)
        assert pooled.shape == (1, TOWERS[tower]["dim"] * 2), \
            "%s pooled %s" % (tower, pooled.shape)
        assert np.isfinite(pooled).all(), "%s non-finite" % tower
        print("[gpu-smoke] %s dim=%d PASS" % (tower, pooled.shape[1]),
              flush=True)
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
    """Synthetic CPU smoke (no models, dry mocks): lock / resume skip /
    dual-pool shapes / manifest / assemble artifacts.  Runs each tower
    twice; the second run must skip every chunk."""
    import shutil
    base = os.path.join(rg.DATA_DIR, "peds_15mer", "_smoke_tmp")
    shutil.rmtree(base, ignore_errors=True)
    out_dir = os.path.join(base, "embeddings")
    os.makedirs(out_dir, exist_ok=True)
    n = 12  # 12 unique -> 2 chunks at chunk_size=10 (tail 2)
    recs = [("id%04d" % i,
             "ACDEFGHIKLMNP" + "QRSTVWYACDEFG"[:2] + "%04d" % i)
            for i in range(n)]
    task_id = "smoke_%d" % os.getpid()
    for tower in TOWER_ORDER:
        run_tower(tower, recs, out_dir, chunk_size=10, task_id=task_id,
                  dry=True)
        run_tower(tower, recs, out_dir, chunk_size=10, task_id=task_id,
                  dry=True)  # resume pass: must skip all
        with open(os.path.join(out_dir, tower, "manifest.json")) as f:
            man = json.load(f)
        assert len(man) == 2, "%s manifest chunks %d" % (tower, len(man))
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


# ------------------------------------------------------------------ main ---

def main():
    ap = argparse.ArgumentParser(
        description="Three-tower embedding extraction (SPEC §3.1)")
    ap.add_argument("--tower", default=None,
                    help="esm2_3B | esmc_600m | esm3_sm | (omit = all)")
    ap.add_argument("--fasta", default=os.path.join(
        rg.DATA_DIR, "processed", "peds_15mer_unique.fasta"))
    ap.add_argument("--out-dir", default=rg.EMB_DIR)
    ap.add_argument("--chunk-size", type=int, default=CHUNK_SIZE_DEFAULT)
    ap.add_argument("--smoke", action="store_true",
                    help="synthetic CPU smoke, no models, no GPU")
    ap.add_argument("--gpu-smoke", action="store_true",
                    help="single-sequence real-model smoke on GPU")
    ap.add_argument("--chain-local", action="store_true",
                    help="SIR-0 override: allow run outside gpuq")
    args = ap.parse_args()

    # --smoke is a pure CPU dry mock (no models, no scheduler work):
    # exempt from the SIR-0 gate.  --gpu-smoke still requires the gate.
    if args.smoke:
        rg.ensure_dirs()
        smoke()
        return
    sir0_gate(args.chain_local)
    rg.ensure_dirs()
    if args.gpu_smoke:
        _install_esm_local_roots_strict()
        gpu_smoke()
        return

    records = parse_fasta(args.fasta)
    assert_fasta(records)
    towers = list(TOWER_ORDER) if args.tower in (None, "all") \
        else [args.tower]
    task_id = os.environ.get("SCHEDULER_TASK_ID",
                             "chain_local_%d" % os.getpid())
    os.makedirs(args.out_dir, exist_ok=True)
    for t in towers:
        run_tower(t, records, args.out_dir, args.chunk_size, task_id)
    if args.tower in (None, "all"):
        assemble_final(args.out_dir)
    print("[extract] ALL TOWERS + ASSEMBLE COMPLETE", flush=True)


if __name__ == "__main__":
    mp.freeze_support()
    main()



