# -*- coding: utf-8 -*-
"""EMBED ALL MISSING TOWERS: esm3_sm (hfc+MyImm), esm_c (hfc+VRC+MyImm), protgpt2 (hfc+VRC+MyImm).
GPU, checkpoint-friendly, NT adaptive batch, EB discipline."""
import os, json, time, glob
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

def save_npz(arr, out_dir, ids, model_name):
    os.makedirs(out_dir, exist_ok=True)
    npz = os.path.join(out_dir, "embeddings.npz")
    np.savez(npz, arr=arr)
    meta = {"dim": arr.shape[1], "n_seqs": len(seqs), "ids": ids, "model": model_name}
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), ensure_ascii=False)
    print(f"  SAVED {npz} shape={arr.shape}")

def is_done(out_dir):
    return os.path.exists(os.path.join(out_dir, "embeddings.npz"))

# fasta paths
FASTAS = {
    "hfc": r"C:/EpiPrev/data/hfc_immunoprev.fasta",
    "vrc": r"C:/EpiPrev/data/vrc_immunoprev.fasta",
    "myimm": r"C:/EpiPrev/data/myimm_sub15k.fasta",
}

# ============ 1. ESM3_SM (hfc + MyImm) ============
print("\n" + "="*50)
print("1. ESM3_SM")
print("="*50)
from esm.pretrained import ESM3
from esm.sdk.api import ESMProtein

esm3_model = ESM3.from_pretrained("esm3_sm_open_v1", device=DEV)
esm3_model = esm3_model.float()
esm3_model.eval()

def embed_esm3(seqs):
    all_emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs):
            p = ESMProtein(sequence=s)
            e = esm3_model.encode(p)
            tokens = e.sequence.unsqueeze(0).to(DEV)
            out = esm3_model.forward(sequence_tokens=tokens)
            emb = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
            all_emb.append(emb)
            if i % 200 == 0:
                print(f"  {i+1}/{len(seqs)} ({time.time()-t0:.0f}s)", flush=True)
    return np.array(all_emb, dtype=np.float32)

for ds in ["hfc", "myimm"]:
    out_dir = os.path.join(EMB_DIRS[ds], "esm3_sm")
    if is_done(out_dir):
        print(f"  {ds} esm3_sm already done"); continue
    ids, seqs = parse_fasta(FASTAS[ds])
    print(f"  esm3_sm {ds}: {len(seqs)} seqs")
    t0 = time.time()
    arr = embed_esm3(seqs)
    save_npz(arr, out_dir, ids, "esm3_sm")
    print(f"  time: {time.time()-t0:.0f}s")

del esm3_model
torch.cuda.empty_cache()

# ============ 2. ESM_C_600M (hfc + VRC + MyImm) ============
print("\n" + "="*50)
print("2. ESM_C_600M")
print("="*50)
from esm.pretrained import ESMC

esmc_model = ESMC.from_pretrained("esmc_600m", device=DEV)
esmc_model.eval()

def embed_esmc(seqs):
    all_emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs):
            # ESMC tokenizer returns token IDs directly
            tokens = torch.tensor([esmc_model.tokenizer.encode(s)], device=DEV)
            out = esmc_model(tokens)
            emb = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
            all_emb.append(emb)
            if i % 200 == 0:
                print(f"  {i+1}/{len(seqs)} ({time.time()-t0:.0f}s)", flush=True)
    return np.array(all_emb, dtype=np.float32)

for ds in ["hfc", "vrc", "myimm"]:
    out_dir = os.path.join(EMB_DIRS[ds], "esm_c_600M")
    if is_done(out_dir):
        print(f"  {ds} esm_c already done"); continue
    ids, seqs = parse_fasta(FASTAS[ds])
    print(f"  esm_c {ds}: {len(seqs)} seqs")
    t0 = time.time()
    arr = embed_esmc(seqs)
    save_npz(arr, out_dir, ids, "esm_c_600M")
    print(f"  time: {time.time()-t0:.0f}s")

del esmc_model
torch.cuda.empty_cache()

# ============ 3. PROTGPT2 (hfc + VRC + MyImm) ============
print("\n" + "="*50)
print("3. PROTGPT2")
print("="*50)
from transformers import AutoModel, AutoTokenizer

pt2_path = "C:/PLM/models/protgpt2"
pt2_tok = AutoTokenizer.from_pretrained(pt2_path, local_files_only=True)
if pt2_tok.pad_token is None:
    pt2_tok.pad_token = pt2_tok.eos_token
pt2_model = AutoModel.from_pretrained(pt2_path, local_files_only=True,
                                       torch_dtype=torch.float16).to(DEV)
pt2_model.eval()

def embed_protgpt2(seqs):
    all_emb = []
    with torch.no_grad():
        for i in range(0, len(seqs), 16):
            batch = seqs[i:i+16]
            enc = pt2_tok(batch, return_tensors="pt", padding=True,
                         truncation=True, max_length=1024)
            enc = {k: v.to(DEV) for k, v in enc.items()}
            out = pt2_model(**enc, output_hidden_states=True)
            hidden = out.hidden_states[-1]
            mask = enc["attention_mask"].unsqueeze(2).float()
            emb = (hidden * mask).sum(1) / mask.sum(1)
            all_emb.append(emb.cpu().float().numpy())
            if (i // 16) % 20 == 0:
                print(f"  {i+len(batch)}/{len(seqs)} ({time.time()-t0:.0f}s)", flush=True)
    return np.concatenate(all_emb, 0).astype(np.float32)

for ds in ["hfc", "vrc", "myimm"]:
    out_dir = os.path.join(EMB_DIRS[ds], "protgpt2")
    if is_done(out_dir):
        print(f"  {ds} protgpt2 already done"); continue
    ids, seqs = parse_fasta(FASTAS[ds])
    print(f"  protgpt2 {ds}: {len(seqs)} seqs")
    t0 = time.time()
    arr = embed_protgpt2(seqs)
    save_npz(arr, out_dir, ids, "protgpt2")
    print(f"  time: {time.time()-t0:.0f}s")

print("\n" + "="*50)
print("ALL EMBEDDING COMPLETE!")
print("="*50)
