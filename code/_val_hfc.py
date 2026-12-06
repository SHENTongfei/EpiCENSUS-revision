# -*- coding: utf-8 -*-
"""Validate hfc 6-tower embeddings (shape/nan/zero) + check extra-pass log."""
import os, glob, json
import numpy as np

d=r"C:/EpiPrev/data/hfc_embeddings/hfc"
print("== hfc embedding validation ==")
for t in ["ankh_base","esm2_650M","esm2_150M","esm2_35M","prot_bert","prot_t5_xl"]:
    npz=os.path.join(d,t,"embeddings.npz")
    if not os.path.exists(npz): print(t,"MISSING"); continue
    a=np.asarray(np.load(npz,allow_pickle=False)["arr"],dtype=np.float32)
    print("%-12s shape=%s nan=%d zero_rows=%d"%(t,a.shape,int(np.isnan(a).sum()),
          int((np.abs(a).sum(1)==0).sum())))

print("== extra pass log ==")
for f in ["C:/EpiPrev/logs/eb_hfc_extra.err","C:/EpiPrev/logs/eb_hfc_extra.out"]:
    if os.path.exists(f):
        print("---",os.path.basename(f),"---")
        print(open(f,encoding="utf-8",errors="replace").read()[-400:])