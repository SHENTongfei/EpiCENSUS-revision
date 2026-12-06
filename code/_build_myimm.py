# -*- coding: utf-8 -*-
"""Build MyImmunity external-2: extract peptides + Y=fraction reactive.
Subsample 15k for probe embedding (CPU-manageable)."""
import os, csv
import numpy as np

AA = set("ACDEFGHIKLMNPQRSTVWY")
p = os.path.join(r"C:/EpiPrev/data/raw/osf_6ht43", "63e0291a2781fc06850094f7")

f = open(p, encoding="utf-8", errors="replace")
rdr = csv.reader(f); hdr = next(rdr)
pep_col = hdr.index("peptide")
n_sample = len(hdr) - pep_col - 1
print("MyImmunity n_cols=%d pep_col=%d n_sample=%d" % (len(hdr), pep_col, n_sample))

seqs, Y = [], []
for row in rdr:
    if not row: continue
    s = row[pep_col].strip().upper()
    if len(s) < 8 or not set(s) <= AA: continue
    try:
        # skip library_member(0), peptide(1), annotation(2) -> samples start col 3
        vals = np.array([float(x) if x.strip() and x.strip() != "NA" else np.nan
                         for x in row[3:]])
    except ValueError:
        continue
    valid = vals[~np.isnan(vals)]
    if len(valid) < 10: continue
    frac = float((valid > 0).mean())
    seqs.append(s); Y.append(frac)
f.close()
Y = np.array(Y, dtype=np.float32)
print("MyImmunity parsed n=%d Y mean=%.3f range=%.4f-%.3f len=%d-%d"
      % (len(seqs), Y.mean(), Y.min(), Y.max(), min(map(len,seqs)), max(map(len,seqs))))

# subsample 15k stratified by Y quantile for probe
rng = np.random.RandomState(42)
idx = rng.choice(len(seqs), min(15000, len(seqs)), replace=False)
sub_s = [seqs[i] for i in idx]; sub_Y = Y[idx]
print("subsample n=%d Y mean=%.3f" % (len(sub_s), sub_Y.mean()))

fa = r"C:/EpiPrev/data/myimm_sub15k.fasta"
with open(fa, "w", encoding="utf-8") as fo:
    for i, s in enumerate(sub_s):
        fo.write(">myi_%d\n%s\n" % (i, s))
np.savez(r"C:/EpiPrev/data/myimm_sub15k.npz", seqs=np.array(sub_s), Y=sub_Y)
print("WROTE", fa)