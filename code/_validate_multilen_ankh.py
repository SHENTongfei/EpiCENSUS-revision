# -*- coding: utf-8 -*-
"""Deep validate multilen ankh embeddings: shape, nan, zero rows, id align."""
import os, json, glob
import numpy as np

d = r"C:/EpiPrev/data/peds_15mer/multilen_embeddings/multilen/ankh_base"
print("dir files:", [os.path.basename(x) for x in glob.glob(os.path.join(d, "*"))])
npz = os.path.join(d, "embeddings.npz")
if not os.path.exists(npz):
    print("embeddings.npz MISSING"); raise SystemExit
arr = np.asarray(np.load(npz, allow_pickle=False)["arr"], dtype=np.float32)
print("shape=%s dtype=%s" % (arr.shape, arr.dtype))
print("nan=%d inf=%d" % (int(np.isnan(arr).sum()), int(np.isinf(arr).sum())))
print("zero_rows=%d  const_rows=%d" % (int((np.abs(arr).sum(1)==0).sum()),
                                       int((np.ptp(arr,axis=1)==0).sum())))
meta = json.load(open(os.path.join(d, "meta.json"), encoding="utf-8"))
print("meta dim=%s n=%s" % (meta.get("dim"), meta.get("n_seqs")))
print("meta ids len=%d" % len(meta["ids"]))
# expected 16525
print("expect rows=16525, actual=%d" % arr.shape[0])
# id format check
print("ids[0]=%r ids[-1]=%r" % (meta["ids"][0], meta["ids"][-1]))
open(r"C:/EpiPrev/logs/multilen_ankh_validate.txt","w").write(
  "shape=%s nan=%d zero_rows=%d meta_dim=%s n_seqs=%s\n" % (arr.shape, int(np.isnan(arr).sum()),
  int((np.abs(arr).sum(1)==0).sum()), meta.get("dim"), meta.get("n_seqs")))
print("WROTE validate")