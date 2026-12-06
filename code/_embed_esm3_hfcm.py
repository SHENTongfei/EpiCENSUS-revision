# -*- coding: utf-8 -*-
"""Embed esm3_sm for hfc + MyImm. GPU."""
import os, sys, time
import numpy as np
import torch

DEV = torch.device("cuda")

def parse_fasta(path):
    ids, seqs = [], []
    cur_id, cur_seq = None, []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line: continue
        if line.startswith(">"):
            if cur_id: ids.append(cur_id); seqs.append("".join(cur_seq))
            cur_id = line[1:].split()[0]; cur_seq = []
        else:
            cur_seq.append(line.upper())
    if cur_id: ids.append(cur_id); seqs.append("".join(cur_seq))
    return ids, seqs

# setup model once
from esm.pretrained import ESM3
from esm.sdk.api import ESMProtein
model = ESM3.from_pretrained("esm3_sm_open_v1", device=DEV)
model = model.float()
model.eval()

def embed_esm3_batch(seqs):
    all_emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs):
            p = ESMProtein(sequence=s)
            e = model.encode(p)
            tokens = e.sequence.unsqueeze(0).to(DEV)
            out = model.forward(sequence_tokens=tokens)
            emb = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
            all_emb.append(emb)
            if i % 100 == 0:
                print(f"  {i+1}/{len(seqs)}", flush=True)
    return np.array(all_emb, dtype=np.float32)

jobs = [
    ("hfc", r"C:/EpiPrev/data/hfc_immunoprev.fasta", r"C:/EpiPrev/data/hfc_embeddings/hfc/esm3_sm"),
    ("myimm", r"C:/EpiPrev/data/myimm_sub15k.fasta", r"C:/EpiPrev/data/myimm_embeddings/myimm/esm3_sm"),
]

for tag, fasta, out_dir in jobs:
    npz = os.path.join(out_dir, "embeddings.npz")
    if os.path.exists(npz):
        try:
            a = np.load(npz)["arr"]
            print(f"{tag} already done ({a.shape})")
            continue
        except:
            pass
    ids, seqs = parse_fasta(fasta)
    print(f"=== esm3_sm {tag}: {len(seqs)} seqs ===")
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    arr = embed_esm3_batch(seqs)
    dt = time.time() - t0
    print(f"  done shape={arr.shape} nan={np.isnan(arr).sum()} time={dt:.0f}s")
    np.savez(npz_path, arr=arr)
    import json
    json.dump({"dim":arr.shape[1], "n_seqs":len(seqs), "ids":ids},
              open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False)
    print(f"  saved")

print("ESM3_SM EMBEDDING DONE")