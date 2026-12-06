# -*- coding: utf-8 -*-
import os
checks = {
    "esm3_sm/hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc/esm3_sm/embeddings.npz",
    "esm3_sm/vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc/esm3_sm/embeddings.npz",
    "esm3_sm/myimm": r"C:/EpiPrev/data/myimm_embeddings/myimm/esm3_sm/embeddings.npz",
    "esm_c/vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc/esm_c_600M/embeddings.npz",
    "esm_c/hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc/esm_c_600M/embeddings.npz",
    "protgpt2/vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc/protgpt2/embeddings.npz",
    "protgpt2/hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc/protgpt2/embeddings.npz",
}
for k, v in checks.items():
    print("%-16s %s" % (k, "DONE" if os.path.exists(v) else "MISSING"))
