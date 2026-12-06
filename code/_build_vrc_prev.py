# -*- coding: utf-8 -*-
"""Build VRC external immunoprevalence: Y = reactive_samples/953 (cohort size,
max observed), sequences = 50-mer from u_pep_id. For hfc->VRC migration probe."""
import os, csv
import numpy as np

VRC = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/VRC_reactivity_validation.csv"
FA = r"C:/EpiPrev/data/vrc_immunoprev.fasta"
OUT = r"C:/EpiPrev/data/vrc_immunoprev_train.npz"

rows = list(csv.DictReader(open(VRC, encoding="utf-8")))
rc = np.array([int(r["reactive samples"]) for r in rows])
total = int(rc.max())  # 953 = cohort size
Y = rc / total
seqs = []
for r in rows:
    seq = r["u_pep_id"].split("_", 2)[-1]
    seqs.append(seq)
print("VRC n=%d  total_cohort=%d  Y range=%.4f-1.0 mean=%.3f  len_min=%d max=%d"
      % (len(seqs), total, Y.min(), Y.mean(), min(map(len,seqs)), max(map(len,seqs))))

with open(FA, "w", encoding="utf-8") as f:
    for i, s in enumerate(seqs):
        f.write(">vrc_%d_%s\n%s\n" % (i, s, s))
np.savez(OUT, seqs=np.array(seqs), Y=Y.astype(np.float32))
print("WROTE", FA, OUT)