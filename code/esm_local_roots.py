"""esm_local_roots -- local PLM root resolver (rebuilt 2026-09-10).

The original module lived on the failed D: drive and was lost with it.
Rebuilt from the surviving contract: map esm-SDK registry names to
verified local weight roots so that `from_pretrained(name)` never needs
the network (HF_HUB_OFFLINE=1 is enforced by _runtime_guard).

Public API (as referenced by REBUILD_SPEC.md / extract_peds_embeds.py):
    install(strict=True)  -> verify every mapped root, raise if missing
    resolve(name)         -> local path for a registry name

Mapping discovered by live probing (2026-09-10):
    esm2_3B           -> C:/PLM/models/esm2_3B            (Transformers dir)
    ESMC_600M_202412  -> HF hub cache snapshot of
                         EvolutionaryScale/esmc-600m-2024-12
    ESM3_sm_open_v0   -> C:/PLM/models/esm3_sm            (esm SDK local dir)

strict=True NEVER falls back to download; a missing root is fatal.
"""
import os
import glob

_ROOTS = {
    "esm2_3B": "C:/PLM/models/esm2_3B",
    "ESMC_600M_202412": None,   # resolved from the HF hub cache on install
    "ESM3_sm_open_v0": "C:/PLM/models/esm3_sm",
}

_STRICT = False


def _hf_snapshot(repo_dirname):
    """Latest snapshot dir for a HF repo inside the local hub cache."""
    base = os.path.join(os.path.expanduser("~"), ".cache", "huggingface",
                        "hub")
    pat = os.path.join(base, "models--" + repo_dirname.replace("/", "--"),
                       "snapshots", "*")
    hits = sorted(d for d in glob.glob(pat) if os.path.isdir(d))
    return hits[-1] if hits else None


def install(strict=False):
    """Verify all mapped roots.  strict=True: any missing root raises;
    never downloads, never falls back to the network."""
    global _STRICT
    _STRICT = bool(strict)
    if _ROOTS["ESMC_600M_202412"] is None:
        snap = _hf_snapshot("EvolutionaryScale/esmc-600m-2024-12")
        if snap:
            _ROOTS["ESMC_600M_202412"] = snap
    for name, root in list(_ROOTS.items()):
        if root is not None and not os.path.isdir(root):
            if _STRICT:
                raise RuntimeError("local PLM root missing for %s: %s"
                                   % (name, root))
            _ROOTS[name] = None
    missing = [n for n, r in _ROOTS.items() if not r]
    if _STRICT and missing:
        raise RuntimeError("no local root for %s (offline mode forbids "
                           "download)" % missing)


def resolve(name):
    """Local path for a registry name; strict mode raises if unknown."""
    root = _ROOTS.get(name)
    if root is None and _STRICT:
        raise RuntimeError("unresolved local PLM root for %r "
                           "(install(strict=True) first)" % name)
    return root
