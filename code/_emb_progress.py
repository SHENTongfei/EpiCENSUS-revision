# -*- coding: utf-8 -*-
"""Check VRC esm2_650M + MyImmunity embedding progress."""
import os, glob
for label, d in [("VRC esm2_650M", r"C:/EpiPrev/data/vrc_embeddings/vrc/esm2_650M"),
                 ("MyImm prot_t5", r"C:/EpiPrev/data/myimm_embeddings/myimm/prot_t5_xl"),
                 ("MyImm esm2_650M", r"C:/EpiPrev/data/myimm_embeddings/myimm/esm2_650M")]:
    npz = os.path.join(d, "embeddings.npz")
    if os.path.exists(npz):
        print(label, "DONE")
    else:
        ck = sorted(glob.glob(os.path.join(d, "rckpt_*.npy")))
        last = os.path.basename(ck[-1]) if ck else "none"
        print(label, "ckpt=%s" % last)