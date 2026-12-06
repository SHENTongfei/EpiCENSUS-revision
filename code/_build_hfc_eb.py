# -*- coding: utf-8 -*-
"""Build hfc fasta from train npz sequences + EB config (GPU) for multi-tower
PLM embedding (P4 screening foundation)."""
import numpy as np, json, os

d = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs = [str(s) for s in d["seqs"]]
FA = r"C:/EpiPrev/data/hfc_immunoprev.fasta"
with open(FA, "w", encoding="utf-8") as f:
    for i, s in enumerate(seqs):
        f.write(">hfc_%d_%s\n%s\n" % (i, s, s))
print("hfc fasta rows=", len(seqs), "->", FA)

cfg = {
  "python": "C:/Users/TS/.conda/envs/EpiPrev/python.exe",
  "output_root": "C:/EpiPrev/data/hfc_embeddings",
  "towers": {
    "ankh_base": {"kind":"ankh","dim":768,"heads":12,"weight":"C:/PLM/models/ankh_base","dtype":"bfloat16"},
    "esm2_650M":{"kind":"esm","dim":1280,"heads":20,"weight":"C:/PLM/models/esm2_650M","dtype":"float16"},
    "esm2_150M":{"kind":"esm","dim":640,"heads":20,"weight":"C:/Users/TS/.cache/huggingface/hub/models--facebook--esm2_t30_150M_UR50D/snapshots/main","dtype":"float16"},
    "esm2_35M":{"kind":"esm","dim":480,"heads":20,"weight":"C:/Users/TS/.cache/huggingface/hub/models--facebook--esm2_t12_35M_UR50D/snapshots/main","dtype":"float16"},
    "prot_bert":{"kind":"bert","dim":1024,"heads":16,"weight":"C:/PLM/models/prot_bert","dtype":"float16"},
    "prot_t5_xl":{"kind":"t5","dim":1024,"heads":16,"weight":"C:/PLM/models/prot_t5_xl","dtype":"bfloat16"}
  },
  "datasets": {
    "hfc": {"type":"fasta","path":FA,"expected_rows":len(seqs)}
  }
}
json.dump(cfg, open(r"C:/EpiPrev/code/eb_hfc_towers.json","w"), ensure_ascii=False, indent=2)
print("wrote eb_hfc_towers.json")