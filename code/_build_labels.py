# -*- coding: utf-8 -*-
"""Build labels.npz from peds_labels_15mer.csv + row2peptide.tsv + emb_ids.txt.
y = reactivity_binary (clf), aggregated per unique peptide. Reports duplicate
consistency before deciding the aggregation rule."""
import csv, os, json
import numpy as np

LAB = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata/peds_labels_15mer.csv"
R2P = r"C:/EpiPrev/data/processed/row2peptide.tsv"
EMB_IDS = r"C:/EpiPrev/data/peds_15mer/embeddings/emb_ids.txt"
OUT_NPZ = r"C:/EpiPrev/data/labels.npz"
OUT_LOG = r"C:/EpiPrev/logs/labels_build.txt"

lines = []
def p(s):
    lines.append(s); print(s)

# 1. labels csv
lab = {}
with open(LAB, encoding="utf-8") as f:
    r = csv.reader(f)
    next(r)
    for row in r:
        if row and row[0]:
            lab[row[0]] = (float(row[1]), int(float(row[2])))
p("labels rows=%d" % len(lab))

# 2. row2peptide
r2p = {}
with open(R2P, encoding="utf-8") as f:
    next(f)
    for ln in f:
        ln = ln.strip()
        if not ln: continue
        a = ln.split("\t")
        if len(a) >= 2:
            r2p[a[0]] = a[1]
p("row2peptide rows=%d" % len(r2p))

# 3. uniq id -> peptide from emb_ids.txt
uniq_ids = [l.strip() for l in open(EMB_IDS, encoding="utf-8") if l.strip()]
uniq_pep = {}
for uid in uniq_ids:
    # uid like uniq_5_AAASAAAAVDTGSGG  -> peptide is part after the last '_'-prefix
    # but peptide itself may contain '_'? 15-mer uses standard AA only, no '_'.
    parts = uid.split("_")
    pep = "_".join(parts[2:]) if len(parts) >= 3 else parts[-1]
    uniq_pep[uid] = pep
p("emb ids=%d unique_peps=%d" % (len(uniq_ids), len(set(uniq_pep.values()))))

# 4. peptide -> list of (reactivity, binary)
pep2lab = {}
for rid, (react, biny) in lab.items():
    pep = r2p.get(rid)
    if pep is None:
        p("WARN no peptide for row %s" % rid)
        continue
    pep2lab.setdefault(pep, []).append((react, biny))
p("unique peptides with labels=%d" % len(pep2lab))

# 5. consistency check on duplicates
n_dup = 0
n_inconsistent = 0
for pep, lst in pep2lab.items():
    if len(lst) > 1:
        n_dup += 1
        bset = {b for _, b in lst}
        if len(bset) > 1:
            n_inconsistent += 1
            if n_inconsistent <= 5:
                p("INCONSISTENT pep=%s bins=%s n=%d" % (pep, sorted(bset), len(lst)))
p("dup peptides=%d inconsistent_binary=%d" % (n_dup, n_inconsistent))

# 6. build y per uniq id. Aggregation: majority binary (mode); tie -> 1.
y = np.zeros(len(uniq_ids), dtype=np.int64)
react = np.zeros(len(uniq_ids), dtype=np.float64)
missing = []
for i, uid in enumerate(uniq_ids):
    pep = uniq_pep[uid]
    lst = pep2lab.get(pep)
    if lst is None:
        missing.append(uid)
        continue
    bins = [b for _, b in lst]
    ys = sorted(set(bins))
    y[i] = (ys[0] if len(ys) == 1 else (max(ys) if bins.count(1) >= bins.count(0) else 0))
    react[i] = np.mean([r for r, _ in lst])
p("missing label ids=%d" % len(missing))
p("y positive rate=%.4f (%d/%d)" % (y.mean(), int(y.sum()), len(y)))

# 7. save
np.savez(OUT_NPZ, ids=np.array(uniq_ids), y=y, reactivity=react)
p("SAVED %s  shape ids=%s y=%s" % (OUT_NPZ, len(uniq_ids), y.shape))
open(OUT_LOG, "w", encoding="utf-8").write("\n".join(lines))
