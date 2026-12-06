# -*- coding: utf-8 -*-
"""Embed esm2_3B for VRC using direct GPU loading (bypass EB for large model)."""
import os, sys, json, time
import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer

print("GPU:", torch.cuda.get_device_name(0))
print("VRAM free: %.1f GiB" % (torch.cuda.mem_get_info()[0]/2**30))

MODEL = "C:/PLM/models/esm2_3B"
FA = r"C:/EpiPrev/data/vrc_immunoprev.fasta"
OUT = r"C:/EpiPrev/data/vrc_embeddings/vrc/esm2_3B/embeddings.npz"
os.makedirs(os.path.dirname(OUT), exist_ok=True)

# parse fasta
ids, seqs = [], []
cur = None
for ln in open(FA):
    ln = ln.strip()
    if not ln: continue
    if ln.startswith(">"): cur = ln[1:].split()[0]; ids.append(cur)
    else: seqs.append(ln)
print("n_seqs=%d" % len(seqs))

print("loading esm2_3B...")
t0 = time.time()
model = AutoModel.from_pretrained(MODEL, local_files_only=True, torch_dtype=torch.float16).cuda()
model.eval()
tok = AutoTokenizer.from_pretrained(MODEL, local_files_only=True)
print("loaded in %.0fs" % (time.time()-t0))

# batch embed
BATCH = 128
embs = []
with torch.no_grad():
    for i in range(0, len(seqs), BATCH):
        batch = seqs[i:i+BATCH]
        enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024)
        enc = {k: v.cuda() for k, v in enc.items()}
        out = model(**enc)
        # mean pool over valid tokens (exclude special tokens)
        mask = enc["attention_mask"].unsqueeze(2).float()
        emb = (out.last_hidden_state * mask).sum(1) / mask.sum(1)
        embs.append(emb.cpu().float().numpy())
        if (i // BATCH) % 10 == 0:
            print("  %d/%d" % (i, len(seqs)))
embs = np.concatenate(embs, 0).astype(np.float32)
print("embedding shape=%s nan=%d" % (embs.shape, int(np.isnan(embs).sum())))

np.savez(OUT, arr=embs)
json.dump({"dim": embs.shape[1], "n_seqs": len(seqs), "ids": ids,
           "model": "esm2_3B", "finite": bool(np.isfinite(embs).all())},
          open(os.path.join(os.path.dirname(OUT), "meta.json"), "w"))
print("SAVED", OUT)