# -*- coding: utf-8 -*-
"""Embed esm_c + protgpt2 for VRC and MyImm (GPU, fast)."""
import os, json, time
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

# setup esm_c
from esm.pretrained import ESMC
esmc = ESMC.from_pretrained("esmc_600m", device=DEV)
esmc.eval()

def embed_esmc(seqs):
    all_emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs):
            token_ids = esmc.tokenizer.encode(s)
            tokens = torch.tensor([token_ids], dtype=torch.long, device=DEV)
            out = esmc(tokens)
            emb = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
            all_emb.append(emb)
            if i % 500 == 0: print(f"  esm_c {i+1}/{len(seqs)}", flush=True)
    return np.array(all_emb, dtype=np.float32)

# setup protgpt2
from transformers import AutoModel, AutoTokenizer
pt2_tok = AutoTokenizer.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True)
if pt2_tok.pad_token is None: pt2_tok.pad_token = pt2_tok.eos_token
pt2_model = AutoModel.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True,
                                       torch_dtype=torch.float16).to(DEV)
pt2_model.eval()

def embed_pt2(seqs):
    all_emb = []
    with torch.no_grad():
        for i in range(0, len(seqs), 16):
            batch = seqs[i:i+16]
            enc = pt2_tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024)
            enc = {k: v.to(DEV) for k, v in enc.items()}
            out = pt2_model(**enc, output_hidden_states=True)
            hidden = out.hidden_states[-1]
            mask = enc["attention_mask"].unsqueeze(2).float()
            emb = (hidden * mask).sum(1) / mask.sum(1)
            all_emb.append(emb.cpu().float().numpy())
            if (i//16) % 50 == 0: print(f"  pt2 {i+len(batch)}/{len(seqs)}", flush=True)
    return np.concatenate(all_emb, 0).astype(np.float32)

jobs = [
    ("vrc", r"C:/EpiPrev/data/vrc_immunoprev.fasta", r"C:/EpiPrev/data/vrc_embeddings/vrc"),
    ("myimm", r"C:/EpiPrev/data/myimm_sub15k.fasta", r"C:/EpiPrev/data/myimm_embeddings/myimm"),
]

for ds, fasta, base in jobs:
    ids, seqs = parse_fasta(fasta)
    for name, fn in [("esm_c_600M", embed_esmc), ("protgpt2", embed_pt2)]:
        out_dir = os.path.join(base, name)
        npz = os.path.join(out_dir, "embeddings.npz")
        if os.path.exists(npz):
            print(f"{ds}/{name} done, skip"); continue
        print(f"=== {ds}/{name}: {len(seqs)} seqs ===")
        os.makedirs(out_dir, exist_ok=True)
        t0 = time.time()
        arr = fn(seqs)
        np.savez(npz, arr=arr)
        json.dump({"dim":arr.shape[1],"n_seqs":len(ids),"ids":ids},
                  open(os.path.join(out_dir,"meta.json"),"w"), ensure_ascii=False)
        print(f"  saved shape={arr.shape} time={time.time()-t0:.0f}s")

print("ALL DONE")