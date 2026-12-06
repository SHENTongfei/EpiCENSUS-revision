# -*- coding: utf-8 -*-
"""Build VRC external fasta (7226 x 50-mer) + labels (min>=1), for EB embedding
and external validation of the trained internal ankh model."""
import os, csv
import numpy as np

REPO = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data"
OUT_FA = r"C:/EpiPrev/data/external/vrc7k/vrc7k.fasta"
OUT_IDS = r"C:/EpiPrev/data/external/vrc7k/vrc7k_ids.txt"
OUT_LAB = r"C:/EpiPrev/data/external/vrc7k/vrc7k_labels.npy"
os.makedirs(os.path.dirname(OUT_FA), exist_ok=True)

vc = os.path.join(REPO, "VRC_reactivity_validation.csv")
rows = list(csv.DictReader(open(vc, encoding="utf-8")))
assert len(rows) == 7226, len(rows)

peps, labels = [], []
for r in rows:
    uid = r["u_pep_id"]
    seq = uid.split("_", 2)[-1]  # 50-mer after prefix
    label = int(float(r["min 1 sample reactive"]))
    peps.append(seq); labels.append(label)

assert len(set(peps)) == 7226, "not unique"
lens = sorted({len(p) for p in peps})
print("n=%d unique=%d min_len=%d max_len=%d" % (len(peps), len(set(peps)), min(lens), max(lens)))

with open(OUT_FA, "w", encoding="utf-8") as f:
    for i, p in enumerate(peps):
        f.write(">vrc_%d_%s\n%s\n" % (i, p, p))
with open(OUT_IDS, "w", encoding="utf-8") as f:
    f.write("\n".join("vrc_%d" % i for i in range(len(peps))))
np.save(OUT_LAB, np.array(labels, dtype=np.int64))
print("pos=%d/%d (%.3f)" % (sum(labels), len(labels), np.mean(labels)))
print("WROTE", OUT_FA)