# -*- coding: utf-8 -*-
"""Embed MyImm esm3_sm + check all tower availability. Then run 8-tower experiment."""
import os, json, time
import numpy as np
import torch

DEV = torch.device("cuda")

# ---- 1. embed MyImm esm3_sm ----
MYIMM_DIR = r"C:/EpiPrev/data/myimm_embeddings/myimm/esm3_sm"
FASTA = r"C:/EpiPrev/data/myimm_sub15k.fasta"
npz = os.path.join(MYIMM_DIR, "embeddings.npz")

if not os.path.exists(npz):
    print("embedding MyImm esm3_sm...")
    def parse_fasta(path):
        ids, seqs = [], []
        cur_id, cur_seq = None, []
        for line in open(path, encoding="utf-8"):
            line = line.strip()
            if not line: continue
            if line.startswith(">"):
                if cur_id: ids.append(cur_id); seqs.append("".join(cur_seq))
                cur_id = line[1:].split()[0]; cur_seq = []
            else: cur_seq.append(line.upper())
        if cur_id: ids.append(cur_id); seqs.append("".join(cur_seq))
        return ids, seqs

    ids, seqs = parse_fasta(FASTA)
    from esm.pretrained import ESM3
    from esm.sdk.api import ESMProtein
    model = ESM3.from_pretrained("esm3_sm_open_v1", device=DEV)
    model = model.float(); model.eval()
    all_emb = []
    with torch.no_grad():
        for i, s in enumerate(seqs):
            p = ESMProtein(sequence=s)
            e = model.encode(p)
            tokens = e.sequence.unsqueeze(0).to(DEV)
            out = model.forward(sequence_tokens=tokens)
            all_emb.append(out.embeddings[0, 1:-1, :].mean(0).cpu().float().numpy())
            if i % 500 == 0: print(f"  {i+1}/{len(seqs)}", flush=True)
    arr = np.array(all_emb, dtype=np.float32)
    os.makedirs(MYIMM_DIR, exist_ok=True)
    np.savez(npz, arr=arr)
    json.dump({"dim":arr.shape[1],"n_seqs":len(ids)}, open(os.path.join(MYIMM_DIR,"meta.json"),"w"))
    print(f"  saved shape={arr.shape}")
    del model; torch.cuda.empty_cache()
else:
    print("MyImm esm3_sm already done")

# ---- 2. check all tower availability ----
ALL = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B","esm3_sm","esm_c_600M","protgpt2"]
DIRS = {"hfc": r"C:/EpiPrev/data/hfc_embeddings/hfc",
        "vrc": r"C:/EpiPrev/data/vrc_embeddings/vrc",
        "myimm": r"C:/EpiPrev/data/myimm_embeddings/myimm"}
common = set(ALL)
for ds, base in DIRS.items():
    avail = set()
    for t in ALL:
        if os.path.exists(os.path.join(base,t,"embeddings.npz")):
            avail.add(t)
    print(f"{ds}: {len(avail)} towers = {sorted(avail)}")
    common &= avail
print(f"\nCOMMON: {len(common)} towers = {sorted(common)}")

# ---- 3. also embed MyImm protgpt2 if missing ----
pgpt2_dir = os.path.join(DIRS["myimm"], "protgpt2")
pgpt2_npz = os.path.join(pgpt2_dir, "embeddings.npz")
if not os.path.exists(pgpt2_npz):
    print("\nembedding MyImm protgpt2...")
    from transformers import AutoModel, AutoTokenizer
    tok = AutoTokenizer.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True)
    if tok.pad_token is None: tok.pad_token = tok.eos_token
    model = AutoModel.from_pretrained("C:/PLM/models/protgpt2", local_files_only=True,
                                       torch_dtype=torch.float16).to(DEV)
    model.eval()
    ids2, seqs2 = parse_fasta(r"C:/EpiPrev/data/myimm_sub15k.fasta")
    all_emb = []
    with torch.no_grad():
        for i in range(0, len(seqs2), 16):
            batch = seqs2[i:i+16]
            enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=1024)
            enc = {k: v.to(DEV) for k, v in enc.items()}
            out = model(**enc, output_hidden_states=True)
            hidden = out.hidden_states[-1]
            mask = enc["attention_mask"].unsqueeze(2).float()
            emb = (hidden * mask).sum(1) / mask.sum(1)
            all_emb.append(emb.cpu().float().numpy())
    arr = np.concatenate(all_emb, 0).astype(np.float32)
    os.makedirs(pgpt2_dir, exist_ok=True)
    np.savez(pgpt2_npz, arr=arr)
    print(f"  saved shape={arr.shape}")
    del model; torch.cuda.empty_cache()
else:
    print("MyImm protgpt2 already done")

# ---- 4. recheck common ----
common2 = set(ALL)
for ds, base in DIRS.items():
    avail = set()
    for t in ALL:
        if os.path.exists(os.path.join(base,t,"embeddings.npz")):
            avail.add(t)
    common2 &= avail
print(f"\nFINAL COMMON: {len(common2)} towers = {sorted(common2)}")