# -*- coding: utf-8 -*-
"""Custom loader: embed esm_c_600M + esm3_sm + protgpt2 for VRC + hfc.
These towers need esm SDK / GPT2 loader (EB doesn't support them natively).
GPU accelerated, atomic checkpoint."""
import os, sys, json, time, glob
import numpy as np
import torch

DEV = torch.device("cuda")
print("GPU:", torch.cuda.get_device_name(0))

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

def atomic_save(arr, path):
    tmp = path + ".tmp"
    np.savez(tmp.replace(".npz",""), arr=arr)
    os.replace(tmp.replace(".npz",""), path.replace(".npz","") + ".npz") if not path.endswith(".npz") else os.replace(tmp.replace(".npz",""), path)

def embed_esmc(seqs, device, batch_size=32):
    """ESM-C 600M via esm SDK."""
    from esm.pretrained import ESMC
    model = ESMC.from_pretrained("esmc_600m", device=device)
    model.eval()
    all_emb = []
    with torch.no_grad():
        for i in range(0, len(seqs), batch_size):
            batch = seqs[i:i+batch_size]
            for s in batch:
                protein_toks = model.tokenizer(s)
                tokens = torch.tensor(protein_toks, device=device).unsqueeze(0)
                out = model(tokens)
                # mean pool excluding BOS/EOS
                emb = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
                all_emb.append(emb)
            if (i // batch_size) % 10 == 0:
                print(f"  esm_c: {i+len(batch)}/{len(seqs)}", flush=True)
    return np.array(all_emb, dtype=np.float32)

def embed_esm3(seqs, device, batch_size=8):
    """ESM3-sm via esm SDK."""
    from esm.pretrained import ESM3
    model = ESM3.from_pretrained("esm3_sm_open_v1", device=device)
    model = model.float()
    model.eval()
    all_emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs):
            from esm.sdk.api import ESMProtein
            p = ESMProtein(sequence=s)
            e = model.encode(p)
            tokens = e.sequence.unsqueeze(0).to(device)
            out = model.forward(sequence_tokens=tokens)
            emb = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
            all_emb.append(emb)
            if i % 20 == 0:
                print(f"  esm3: {i+1}/{len(seqs)}", flush=True)
    return np.array(all_emb, dtype=np.float32)

def embed_protgpt2(seqs, device, batch_size=16):
    """ProtGPT2 via GPT2LMHeadModel (hidden states, NOT lm_head logits)."""
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True)
    model = AutoModel.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True,
                                       torch_dtype=torch.float16).to(device)
    model.eval()
    all_emb = []
    with torch.no_grad():
        for i in range(0, len(seqs), batch_size):
            batch = seqs[i:i+batch_size]
            enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024)
            enc = {k: v.to(device) for k, v in enc.items()}
            out = model(**enc, output_hidden_states=True)
            # last layer hidden states, mean pool over non-pad tokens
            hidden = out.hidden_states[-1]  # [B, L, D]
            mask = enc["attention_mask"].unsqueeze(2).float()
            emb = (hidden * mask).sum(1) / mask.sum(1)  # [B, D]
            all_emb.append(emb.cpu().float().numpy())
            if (i // batch_size) % 10 == 0:
                print(f"  protgpt2: {i+len(batch)}/{len(seqs)}", flush=True)
    return np.concatenate(all_emb, 0).astype(np.float32)

# ---- main ----
TASKS = [
    # (name, embed_fn, fasta_path, out_dir)
    ("esm_c_600M", embed_esmc, r"C:/EpiPrev/data/vrc_immunoprev.fasta", r"C:/EpiPrev/data/vrc_embeddings/vrc/esm_c_600M"),
    ("esm_c_600M", embed_esmc, r"C:/EpiPrev/data/hfc_immunoprev.fasta", r"C:/EpiPrev/data/hfc_embeddings/hfc/esm_c_600M"),
    ("protgpt2", embed_protgpt2, r"C:/EpiPrev/data/vrc_immunoprev.fasta", r"C:/EpiPrev/data/vrc_embeddings/vrc/protgpt2"),
    ("protgpt2", embed_protgpt2, r"C:/EpiPrev/data/hfc_immunoprev.fasta", r"C:/EpiPrev/data/hfc_embeddings/hfc/protgpt2"),
    ("esm3_sm", embed_esm3, r"C:/EpiPrev/data/vrc_immunoprev.fasta", r"C:/EpiPrev/data/vrc_embeddings/vrc/esm3_sm"),
    ("esm3_sm", embed_esm3, r"C:/EpiPrev/data/hfc_immunoprev.fasta", r"C:/EpiPrev/data/hfc_embeddings/hfc/esm3_sm"),
]

for name, fn, fasta, out_dir in TASKS:
    npz_path = os.path.join(out_dir, "embeddings.npz")
    if os.path.exists(npz_path):
        print(f"{name} {os.path.basename(out_dir)} already done, skip")
        continue
    ids, seqs = parse_fasta(fasta)
    print(f"\n=== {name} → {os.path.basename(out_dir)} ({len(seqs)} seqs) ===")
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    try:
        arr = fn(seqs, DEV)
        dt = time.time() - t0
        print(f"  done: shape={arr.shape} nan={np.isnan(arr).sum()} time={dt:.0f}s")
        np.savez(npz_path, arr=arr)
        # write meta
        meta = {"dim": arr.shape[1], "n_seqs": len(seqs), "ids": ids, "model": name}
        json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False)
        print(f"  saved {npz_path}")
    except Exception as e:
        print(f"  ERROR: {e}")
        continue

print("\nALL CUSTOM EMBEDDING DONE")
