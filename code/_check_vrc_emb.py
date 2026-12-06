# -*- coding: utf-8 -*-
"""Verify VRC ankh embedding ids align with vrc7k_ids.txt + labels; then run
external-1 VRC validation (frozen internal ankh model vs Dolphyn published)."""
import json, numpy as np, os

EMB = r"C:/EpiPrev/data/external/vrc7k/embeddings/vrc/ankh_base"
meta = json.load(open(os.path.join(EMB, "meta.json"), encoding="utf-8"))
ids = meta["ids"]
vids = [l.strip() for l in open(r"C:/EpiPrev/data/external/vrc7k/vrc7k_ids.txt", encoding="utf-8") if l.strip()]
print("meta ids:", len(ids), "vrc ids:", len(vids))
print("meta ids == vrc ids order:", ids == vids)
print("n_seqs:", meta.get("n_seqs"), "dim:", meta.get("dim"))
labs = np.load(r"C:/EpiPrev/data/external/vrc7k/vrc7k_labels.npy")
print("labels:", len(labs), "pos:", int(labs.sum()))
arr = np.load(os.path.join(EMB, "embeddings.npz"), allow_pickle=False)
print("embed keys:", list(arr.keys()))
a = np.asarray(arr[list(arr.keys())[0]])
print("embed shape:", a.shape, "dtype:", a.dtype, "nan:", int(np.isnan(a).sum()))
open(r"C:/EpiPrev/logs/vrc_emb_check.txt", "w", encoding="utf-8").write(
    "ids_align=%s n=%d pos=%d shape=%s\n" % (ids == vids, len(ids), int(labs.sum()), a.shape))
print("WROTE check")