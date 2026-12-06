# -*- coding: utf-8 -*-
"""Build external immunoprevalence labels + sequences for VRC + TBprog.
VRC: 'reactive samples' count / n_total (need n_total from cohort).
TBprog: counts_annotated_TBprog per-sample matrix -> fraction reactive.
Inspect structures, then build (seq, Y) for migration probe."""
import os, csv
import numpy as np

AA = set("ACDEFGHIKLMNPQRSTVWY")

# ---- VRC ----
vrc = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/VRC_reactivity_validation.csv"
rows = list(csv.DictReader(open(vrc, encoding="utf-8")))
print("VRC n=%d cols=%s" % (len(rows), list(rows[0].keys())))
# u_pep_id has prefix + seq; 'reactive samples' = count. Check total cohort size
rc = [int(r["reactive samples"]) for r in rows]
print("VRC 'reactive samples' max=%d p99=%d" % (max(rc), int(np.percentile(rc, 99))))
# is there a cohort size? min 1/2/5 thresholds imply a donor count. We'll need n_total.
# Try to infer: if 'min 5' present, cohort likely >=5; exact unknown.

# ---- TBprog counts ----
tb = r"C:/EpiPrev/data/raw/osf_6ht43/counts_annotated_TBprog.csv"
if not os.path.exists(tb):
    # find by osf id
    import glob
    tb = [p for p in glob.glob(r"C:/EpiPrev/data/raw/osf_6ht43/*") if p][0]  # placeholder
print("TBprog path exists:", os.path.exists(tb))
# read TBprog header + rows
if os.path.exists(tb):
    f = open(tb, encoding="utf-8", errors="replace")
    rdr = csv.reader(f); hdr = next(rdr)
    row = next(rdr)
    print("TBprog n_cols=%d first_id=%r sample_cols_first=%s" % (len(hdr), row[0], hdr[1:4]))
    print("TBprog first values:", [float(x) for x in row[1:5]])
    f.close()