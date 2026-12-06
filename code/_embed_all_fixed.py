# -*- coding: utf-8 -*-
"""Fix bugs + embed ALL missing towers. GPU, sequential."""
import os, sys, json, time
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

def save_emb(arr, ids, out_dir, name):
    os.makedirs(out_dir, exist_ok=True)
    npz = os.path.join(out_dir, "embeddings.npz")
    np.savez(npz, arr=arr)
    json.dump({"dim":arr.shape[1],"n_seqs":len(ids),"ids":ids,"model":name},
              open(os.path.join(out_dir,"meta.json"),"w"), ensure_ascii=False)
    print(f"  SAVED {npz} shape={arr.shape}")

FASTAS = {
    "hfc": r"C:/EpiPrev/data/hfc_immunoprev.fasta",
    "vrc": r"C:/EpiPrev/data/vrc_immunoprev.fasta",
    "myimm": r"C:/EpiPrev/data/myimm_sub15k.fasta",
}
OUT_BASE = {
    "hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc",
    "vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc",
    "myimm": r"C:/EpiPrev/data/myimm_embeddings/myimm",
}

# ===== 1. esm3_sm for hfc + MyImm =====
print("\n===== esm3_sm =====")
from esm.pretrained import ESM3
from esm.sdk.api import ESMProtein
model_esm3 = ESM3.from_pretrained("esm3_sm_open_v1", device=DEV)
model_esm3 = model_esm3.float()
model_esm3.eval()

def embed_esm3(seqs):
    emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs):
            p = ESMProtein(sequence=s)
            e = model_esm3.encode(p)
            tokens = e.sequence.unsqueeze(0).to(DEV)
            out = model_esm3.forward(sequence_tokens=tokens)
            emb.append(out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy())
            if i % 200 == 0: print(f"  {i+1}/{len(seqs)}", flush=True)
    return np.array(emb, dtype=np.float32)

for tag in ["myimm", "hfc"]:
    npz = os.path.join(OUT_BASE[tag], "esm3_sm", "embeddings.npz")
    if os.path.exists(npz):
        print(f"esm3_sm {tag} already done"); continue
    ids, seqs = parse_fasta(FASTAS[tag])
    print(f"esm3_sm {tag}: {len(seqs)} seqs")
    arr = embed_esm3(seqs)
    save_emb(arr, ids, os.path.join(OUT_BASE[tag], "esm3_sm"), "esm3_sm")
del model_esm3; torch.cuda.empty_cache()

# ===== 2. esm_c_600M (FIXED tokenizer API) =====
print("\n===== esm_c_600M =====")
from esm.pretrained import ESMC
model_esmc = ESMC.from_pretrained("esmc_600m", device=DEV)
model_esmc.eval()

def embed_esmc(seqs):
    emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs):
            # ESMC tokenizer returns token IDs directly
            tokens = model_esmc.tokenizer.encode(s)
            if hasattr(tokens, 'ids'):
                token_ids = tokens.ids  # transformers tokenizer
            else:
                token_ids = tokens  # already tensor/list
            tok_tensor = torch.tensor(token_ids, device=DEV).unsqueeze(0)
            out = model_esmc(tok_tensor)
            # mean pool excluding BOS/EOS
            e = out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy()
            emb.append(e)
            if i % 200 == 0: print(f"  {i+1}/{len(seqs)}", flush=True)
    return np.array(emb, dtype=np.float32)

for tag in ["vrc", "hfc"]:
    npz = os.path.join(OUT_BASE[tag], "esm_c_600M", "embeddings.npz")
    if os.path.exists(npz):
        print(f"esm_c {tag} already done"); continue
    ids, seqs = parse_fasta(FASTAS[tag])
    print(f"esm_c {tag}: {len(seqs)} seqs")
    arr = embed_esmc(seqs)
    save_emb(arr, ids, os.path.join(OUT_BASE[tag], "esm_c_600M"), "esm_c_600M")
del model_esmc; torch.cuda.empty_cache()

# ===== 3. protgpt2 (FIXED pad token) =====
print("\n===== protgpt2 =====")
from transformers import AutoModel, AutoTokenizer
tok_pg = AutoTokenizer.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True)
if tok_pg.pad_token is None:
    tok_pg.pad_token = tok_pg.eos_token
model_pg = AutoModel.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True,
                                       torch_dtype=torch.float16).to(DEV)
model_pg.eval()

def embed_protgpt2(seqs, batch_size=32):
    emb = []
    with torch.no_grad():
        for i in range(0, len(seqs), batch_size):
            batch = seqs[i:i+batch_size]
            enc = tok_pg(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024)
            enc = {k: v.to(DEV) for k, v in enc.items()}
            out = model_pg(**enc, output_hidden_states=True)
            hidden = out.hidden_states[-1]
            mask = enc["attention_mask"].unsqueeze(2).float()
            e = (hidden * mask).sum(1) / mask.sum(1)
            emb.append(e.cpu().float().numpy())
            if (i // batch_size) % 20 == 0:
                print(f"  {i+len(batch)}/{len(seqs)}", flush=True)
    return np.concatenate(emb, 0).astype(np.float32)

for tag in ["vrc", "hfc"]:
    npz = os.path.join(OUT_BASE[tag], "protgpt2", "embeddings.npz")
    if os.path.exists(npz):
        print(f"protgpt2 {tag} already done"); continue
    ids, seqs = parse_fasta(FASTAS[tag])
    print(f"protgpt2 {tag}: {len(seqs)} seqs")
    arr = embed_protgpt2(seqs)
    save_emb(arr, ids, os.path.join(OUT_BASE[tag], "protgpt2"), "protgpt2")
del model_pg; torch.cuda.empty_cache()

print("\nALL EMBEDDING DONE")
# verify
for tag in ["hfc","vrc","myimm"]:
    for t in ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B","esm3_sm","esm_c_600M","protgpt2"]:
        p = os.path.join(OUT_BASE[tag], t, "embeddings.npz")
        if not os.path.exists(p):
            print(f"STILL MISSING: {tag}/{t}")
print("verify done")