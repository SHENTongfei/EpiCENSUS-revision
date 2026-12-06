# -*- coding: utf-8 -*-
"""Build SISCAPA external-2: extract peptide sequences + Y=fraction reactive
over ~96 samples. Also subsample MyImmunity for later. Save npz + fasta."""
import os, csv
import numpy as np

AA = set("ACDEFGHIKLMNPQRSTVWY")
OSF = r"C:/EpiPrev/data/raw/osf_6ht43"

def is_pep(s):
    return len(s) >= 8 and set(s.upper()) <= AA

# ---- SISCAPA ----
p = os.path.join(OSF, "63e029077d01870674bc48b8")
f = open(p, encoding="utf-8", errors="replace")
rdr = csv.reader(f); hdr = next(rdr)
pep_col = hdr.index("peptide")
n_sample = len(hdr) - pep_col - 1
seqs, Y = [], []
for row in rdr:
    if not row: continue
    s = row[pep_col].strip().upper()
    if not is_pep(s): continue
    try:
        vals = np.array([float(x) if x.strip() and x.strip() != "NA" else np.nan for x in row[pep_col+1:]])
    except ValueError:
        continue
    valid = vals[~np.isnan(vals)]
    if len(valid) < 10: continue
    frac = float((valid > 0).mean())
    seqs.append(s); Y.append(frac)
f.close()
Y = np.array(Y, dtype=np.float32)
print("SISCAPA n=%d n_sample=%d Y mean=%.3f range=%.3f-%.3f len=%d-%d"
      % (len(seqs), n_sample, Y.mean(), Y.min(), Y.max(),
         min(map(len,seqs)), max(map(len,seqs))))

fa = r"C:/EpiPrev/data/siscapa_immunoprev.fasta"
with open(fa, "w", encoding="utf-8") as fo:
    for i, s in enumerate(seqs):
        fo.write(">siscapa_%d\n%s\n" % (i, s))
np.savez(r"C:/EpiPrev/data/siscapa_immunoprev.npz", seqs=np.array(seqs), Y=Y)
print("WROTE", fa)