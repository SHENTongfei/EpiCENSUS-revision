# -*- coding: utf-8 -*-
"""Build TBprog external dataset: extract peptides + Y=fraction reactive.
TB is Mycobacterium tuberculosis (BACTERIUM - same kingdom as gut bacteria!).
Then run 20% FT binary classification to check if it beats VRC."""
import os, csv
import numpy as np

AA = set("ACDEFGHIKLMNPQRSTVWY")
OSF = r"C:/EpiPrev/data/raw/osf_6ht43"
p = os.path.join(OSF, "63e0297278a62305dc99d911")  # counts_annotated_TBprog.csv

f = open(p, encoding="utf-8", errors="replace")
rdr = csv.reader(f)
hdr = next(rdr)
# find peptide column
pep_col = hdr.index("peptide") if "peptide" in hdr else 5  # from header inspection
n_sample = len(hdr) - pep_col - 1
print("TBprog n_cols=%d pep_col=%d n_sample=%d" % (len(hdr), pep_col, n_sample))
print("first sample col: %r" % hdr[pep_col+1])

seqs, Y = [], []
skipped = 0
for row in rdr:
    if not row: continue
    s = row[pep_col].strip().upper()
    if len(s) < 8 or not set(s) <= AA:
        skipped += 1; continue
    try:
        vals = np.array([float(x) if x.strip() and x.strip() != "NA" else np.nan
                         for x in row[pep_col+1:]])
    except ValueError:
        skipped += 1; continue
    valid = vals[~np.isnan(vals)]
    if len(valid) < 5: continue
    frac = float((valid > 0).mean())
    seqs.append(s); Y.append(frac)
f.close()
Y = np.array(Y, dtype=np.float32)
print("TBprog n=%d skipped=%d Y mean=%.3f range=%.4f-%.3f len=%d-%d"
      % (len(seqs), skipped, Y.mean(), Y.min(), Y.max(), min(map(len,seqs)), max(map(len,seqs))))

fa = r"C:/EpiPrev/data/tbprog_immunoprev.fasta"
with open(fa, "w", encoding="utf-8") as fo:
    for i, s in enumerate(seqs):
        fo.write(">tbp_%d\n%s\n" % (i, s))
np.savez(r"C:/EpiPrev/data/tbprog_immunoprev.npz", seqs=np.array(seqs), Y=Y)
print("WROTE", fa)

# ---- also build the fasta to embed ----
print("\nfasta ready for GPU embedding: %d sequences, %d unique" % (len(seqs), len(set(seqs))))