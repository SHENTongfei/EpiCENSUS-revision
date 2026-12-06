# -*- coding: utf-8 -*-
"""Inspect IEDB export columns + sample values to find the real epitope seq col."""
import itertools, csv, collections

IEDB = r"C:/EpiPrev/data/raw/osf_6ht43/63e027dc6946a005ff7a3e2c"
AA = set("ACDEFGHIKLMNPQRSTVWY")
with open(IEDB, encoding="utf-8", errors="replace") as f:
    lines = itertools.islice(f, 1, None)
    rdr = csv.DictReader(lines)
    cols = rdr.fieldnames
    print("n_cols=", len(cols))
    rows = [next(rdr) for _ in range(5)]
    # per-column: count of AA-pure values among first 200 rows + sample
    r2 = []
    with open(IEDB, encoding="utf-8", errors="replace") as f2:
        it = itertools.islice(f2, 1, None); rd2 = csv.DictReader(it)
        for i, row in enumerate(rd2):
            if i >= 300: break
            r2.append(row)
    for c in cols:
        vals = [ (r.get(c) or "").strip() for r in r2 ]
        aa_pure = sum(1 for v in vals if v and set(v) <= AA)
        lens = [len(v) for v in vals if v]
        print("col=%-22r aa_pure=%d/300 len_sample=%r sample=%r" %
              (c, aa_pure, lens[:4], (vals[0] or "")[:60]))
