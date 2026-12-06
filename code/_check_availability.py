# -*- coding: utf-8 -*-
"""Check which towers have valid embeddings for each dataset. Auto-detect."""
import os
import numpy as np

EMB_DIRS = {
    "hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc",
    "vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc",
    "myimm": r"C:/EpiPrev/data/myimm_embeddings/myimm",
}
ALL_TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base",
              "esm2_3B","esm3_sm","esm_c_600M","protgpt2"]

for ds, base in EMB_DIRS.items():
    avail = []
    for t in ALL_TOWERS:
        npz = os.path.join(base, t, "embeddings.npz")
        if os.path.exists(npz):
            sz = os.path.getsize(npz)
            if sz > 1000:  # non-trivial size
                avail.append(f"{t}({sz//2**20}MB)")
    print(f"{ds}: {len(avail)} towers → {avail}")

# find intersection
common = set(ALL_TOWERS)
for ds, base in EMB_DIRS.items():
    ds_avail = set()
    for t in ALL_TOWERS:
        npz = os.path.join(base, t, "embeddings.npz")
        if os.path.exists(npz) and os.path.getsize(npz) > 1000:
            ds_avail.add(t)
    common &= ds_avail
print(f"\nCOMMON towers (all 3 datasets): {sorted(common)}")