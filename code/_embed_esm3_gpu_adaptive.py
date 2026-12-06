# -*- coding: utf-8 -*-
"""esm3_sm hfc 46k GPU embedding with EB dynamic adaptive batching.
Start batch=1, expand to 4 if no OOM, shrink on OOM. Checkpoint resume.
fp32 model (~5GB), GPU 14.7GiB free → safe."""
import os, json, time, glob
import numpy as np
import torch

DEV = torch.device("cuda")
OUT_DIR = r"C:/EpiPrev/data/hfc_embeddings/hfc/esm3_sm"
FASTA = r"C:/EpiPrev/data/hfc_immunoprev.fasta"
CKPT = os.path.join(OUT_DIR, "rckpt_dynamic.npy")
print("GPU:", torch.cuda.get_device_name(0))
print("VRAM: %.1f GiB free" % (torch.cuda.mem_get_info()[0]/2**30))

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

ids, seqs = parse_fasta(FASTA)
print(f"hfc: {len(seqs)} seqs, max_len={max(len(s) for s in seqs)}")

# ---- load model on GPU ----
print("loading esm3_sm on GPU...")
from esm.pretrained import ESM3
from esm.sdk.api import ESMProtein
model = ESM3.from_pretrained("esm3_sm_open_v1", device=DEV)
model = model.float()
model.eval()
print("model loaded, VRAM: %.1f GiB free" % (torch.cuda.mem_get_info()[0]/2**30))

# ---- checkpoint resume ----
start_idx = 0
all_emb = []
if os.path.exists(CKPT):
    try:
        partial = np.load(CKPT, allow_pickle=False)
        all_emb = list(partial["arr"])
        start_idx = len(all_emb)
        print(f"resumed from checkpoint: {start_idx}/{len(seqs)}")
    except:
        print("checkpoint corrupted, starting fresh")

if start_idx >= len(seqs):
    print("all done!")
    np.savez(os.path.join(OUT_DIR, "embeddings.npz"), arr=np.array(all_emb, dtype=np.float32))
    import sys; sys.exit(0)

# ---- dynamic adaptive batch embedding (EB skill) ----
batch_size = 1  # start conservative, expand if no OOM
MAX_BATCH = 8
t0 = time.time()
emb_buffer = all_emb  # continue from checkpoint
i = start_idx

print("starting dynamic adaptive embedding...")
with torch.no_grad():
    while i < len(seqs):
        try:
            # try current batch_size
            batch_seqs = seqs[i:i+batch_size]
            batch_emb = []
            for s in batch_seqs:
                p = ESMProtein(sequence=s)
                e = model.encode(p)
                tokens = e.sequence.unsqueeze(0).to(DEV)
                out = model.forward(sequence_tokens=tokens)
                emb = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
                batch_emb.append(emb)

            emb_buffer.extend(batch_emb)
            i += len(batch_seqs)

            # dynamic batch expansion (EB: expand if no OOM)
            if batch_size < MAX_BATCH and i % 500 == 0:
                free_gb = torch.cuda.mem_get_info()[0] / 2**30
                if free_gb > 8.0:
                    batch_size = min(batch_size + 1, MAX_BATCH)

            # checkpoint every 2000 sequences
            if i % 2000 == 0:
                np.savez(CKPT, arr=np.array(emb_buffer, dtype=np.float32))
                elapsed = time.time() - t0
                rate = (i - start_idx) / elapsed
                eta = (len(seqs) - i) / rate / 60
                free_gb = torch.cuda.mem_get_info()[0] / 2**30
                print(f"  {i}/{len(seqs)} batch={batch_size} rate={rate:.0f}/s "
                      f"ETA={eta:.0f}min VRAM_free={free_gb:.1f}GiB", flush=True)

        except RuntimeError as e:
            if "out of memory" in str(e).lower():
                torch.cuda.empty_cache()
                batch_size = max(1, batch_size // 2)
                print(f"  OOM! shrunk batch to {batch_size}", flush=True)
            else:
                raise e

# ---- save ----
arr = np.array(emb_buffer, dtype=np.float32)
print(f"\ndone! shape={arr.shape} nan={np.isnan(arr).sum()}")
save_path = os.path.join(OUT_DIR, "embeddings.npz")
np.savez(save_path, arr=arr)
json.dump({"dim":arr.shape[1],"n_seqs":len(ids),"ids":ids,"model":"esm3_sm"},
          open(os.path.join(OUT_DIR,"meta.json"),"w"), ensure_ascii=False)
# clean checkpoint
if os.path.exists(CKPT): os.remove(CKPT)
print(f"SAVED {save_path}")
print(f"total time: {(time.time()-t0)/60:.1f} min")