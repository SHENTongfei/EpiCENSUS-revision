# -*- coding: utf-8 -*-
"""Embed ALL missing towers for hfc: esm3_sm, esm_c_600M, protgpt2.
Fixed bugs: esmc tokenizer, protgpt2 pad_token, esm3 OOM (use fp16 + small batch)."""
import os, json, time, sys
import numpy as np
import torch

DEV = torch.device("cuda")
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

def save_emb(arr, out_dir, ids, name):
    os.makedirs(out_dir, exist_ok=True)
    npz = os.path.join(out_dir, "embeddings.npz")
    np.savez(npz, arr=arr)
    json.dump({"dim":arr.shape[1],"n_seqs":len(ids),"ids":ids,"model":name},
              open(os.path.join(out_dir,"meta.json"),"w"), ensure_ascii=False)
    print(f"  SAVED {npz} shape={arr.shape} nan={np.isnan(arr).sum()}")

FASTA = r"C:/EpiPrev/data/hfc_immunoprev.fasta"
HFC_BASE = r"C:/EpiPrev/data/hfc_embeddings/hfc"
ids_h, seqs_h = parse_fasta(FASTA)
print(f"hfc: {len(seqs_h)} seqs")

# ===== 1. esm_c_600M (FIXED tokenizer) =====
print("\n=== esm_c_600M ===")
npz_c = os.path.join(HFC_BASE, "esm_c_600M", "embeddings.npz")
if not os.path.exists(npz_c):
    from esm.pretrained import ESMC
    esmc = ESMC.from_pretrained("esmc_600m", device=DEV)
    esmc.eval()
    t0 = time.time()
    all_emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs_h):
            # FIX: use .encode() which returns list of int token IDs
            token_ids = esmc.tokenizer.encode(s)
            tokens = torch.tensor([token_ids], dtype=torch.long, device=DEV)
            out = esmc_model(tokens) if False else esmc(tokens)
            emb = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
            all_emb.append(emb)
            if i % 500 == 0:
                print(f"  {i+1}/{len(seqs_h)} ({time.time()-t0:.0f}s)", flush=True)
                if i > 0:
                    np.savez(npz_c.replace('.npz','_partial.npz'), arr=np.array(all_emb))
    arr_c = np.array(all_emb, dtype=np.float32)
    print(f"  done shape={arr_c.shape} time={time.time()-t0:.0f}s")
    save_emb(arr_c, os.path.join(HFC_BASE, "esm_c_600M"), ids_h, "esm_c_600M")
    del esmc; torch.cuda.empty_cache()
else:
    print("  already done")

# ===== 2. protgpt2 (FIXED pad_token) =====
print("\n=== protgpt2 ===")
npz_p = os.path.join(HFC_BASE, "protgpt2", "embeddings.npz")
if not os.path.exists(npz_p):
    from transformers import AutoModel, AutoTokenizer
    pt2_tok = AutoTokenizer.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True)
    if pt2_tok.pad_token is None:
        pt2_tok.pad_token = pt2_tok.eos_token  # FIX: set pad token
    pt2_model = AutoModel.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True,
                                           torch_dtype=torch.float16).to(DEV)
    pt2_model.eval()
    t0 = time.time()
    all_emb = []
    with torch.no_grad():
        for i in range(0, len(seqs_h), 16):
            batch = seqs_h[i:i+16]
            enc = pt2_tok(batch, return_tensors="pt", padding=True,
                         truncation=True, max_length=1024)
            enc = {k: v.to(DEV) for k, v in enc.items()}
            out = pt2_model(**enc, output_hidden_states=True)
            hidden = out.hidden_states[-1]
            mask = enc["attention_mask"].unsqueeze(2).float()
            emb = (hidden * mask).sum(1) / mask.sum(1)
            all_emb.append(emb.cpu().float().numpy())
            if (i // 16) % 100 == 0:
                print(f"  {i+len(batch)}/{len(seqs_h)} ({time.time()-t0:.0f}s)", flush=True)
    arr_p = np.concatenate(all_emb, 0).astype(np.float32)
    print(f"  done shape={arr_p.shape} time={time.time()-t0:.0f}s")
    save_emb(arr_p, os.path.join(HFC_BASE, "protgpt2"), ids_h, "protgpt2")
    del pt2_model; torch.cuda.empty_cache()
else:
    print("  already done")

# ===== 3. esm3_sm (CPU mode to avoid OOM, batch=1) =====
print("\n=== esm3_sm (CPU mode to avoid OOM) ===")
npz_s = os.path.join(HFC_BASE, "esm3_sm", "embeddings.npz")
if not os.path.exists(npz_s):
    from esm.pretrained import ESM3
    from esm.sdk.api import ESMProtein
    # load on CPU (safe from OOM)
    esm3 = ESM3.from_pretrained("esm3_sm_open_v1", device=torch.device("cpu"))
    esm3 = esm3.float()
    esm3.eval()
    t0 = time.time()
    all_emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs_h):
            p = ESMProtein(sequence=s)
            e = esm3.encode(p)
            tokens = e.sequence.unsqueeze(0)  # CPU
            out = esm3.forward(sequence_tokens=tokens)
            emb = out.embeddings[0, 1:-1, :].mean(0).float().numpy()
            all_emb.append(emb)
            if i % 100 == 0:
                elapsed = time.time()-t0
                eta = elapsed/(i+1)*(len(seqs_h)-i-1)
                print(f"  {i+1}/{len(seqs_h)} ({elapsed:.0f}s, ETA={eta/60:.0f}min)", flush=True)
                if i > 0 and i % 2000 == 0:
                    np.savez(npz_s.replace('.npz','_partial.npz'), arr=np.array(all_emb))
    arr_s = np.array(all_emb, dtype=np.float32)
    print(f"  done shape={arr_s.shape} time={time.time()-t0:.0f}s")
    save_emb(arr_s, os.path.join(HFC_BASE, "esm3_sm"), ids_h, "esm3_sm")
else:
    print("  already done")

print("\n=== ALL HFC TOWER EMBEDDING COMPLETE ===")