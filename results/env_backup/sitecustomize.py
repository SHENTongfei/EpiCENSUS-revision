"""DSR local model routing: keep ESM-C/ESM3 offline and GPU-first.

[UPDATED 2026-09-09] D 盘（外接 WD My Passport，坏道报废）已不可访问，
原先指向 D:/PIACE_PLM 的所有权重全部重下到 C 盘。本路由已改为：
  esm3     -> C:/PLM/models/esm3_sm
  esmc-600 -> C:/Users/TS/.cache/.../models--EvolutionaryScale--esmc-600m-2024-12/snapshots/<rev>

设置 DSR_DISABLE_ESM_LOCAL_PATCH=1 可禁用本路由（仅用于故障对照）。
模板副本：C:/Users/TS/.workbuddy/skills/do-sci-research/references/sitecustomize_esm_local.py
"""
from __future__ import annotations

import os
from pathlib import Path

if os.environ.get("DSR_DISABLE_ESM_LOCAL_PATCH") != "1":
    try:
        import esm.pretrained as _pretrained
        import esm.utils.constants.esm3 as _constants

        _original_data_root = _constants.data_root
        _local_roots = {
            "esm3": Path(r"C:/PLM/models/esm3_sm"),
            "esmc-600": Path(
                r"C:/Users/TS/.cache/huggingface/hub/"
                r"models--EvolutionaryScale--esmc-600m-2024-12/"
                r"snapshots/e4d83bc7e10fd55c92e598e545f4a76bf04a6e5c"
            ),
        }

        def _local_data_root(model: str) -> Path:
            for prefix, root in _local_roots.items():
                if model.startswith(prefix) and root.exists():
                    return root
            return _original_data_root(model)

        _constants.data_root = _local_data_root
        _pretrained.data_root = _local_data_root
    except Exception:
        # Do not break unrelated Python programs if esm is unavailable.
        pass
