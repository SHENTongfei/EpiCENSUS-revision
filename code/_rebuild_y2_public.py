# -*- coding: utf-8 -*-
"""Robust IEDB parse: skip 1 group-header line, use raw field index 2
(Epitope group 'Description') as the epitope sequence. Rebuild y2_public."""
import csv, hashlib, json, itertools

IEDB = r"C:/EpiPrev/data/raw/osf_6ht43/63e027dc6946a005ff7a3e2c"
R2P = r"C:/EpiPrev/data/processed/row2peptide.tsv"
OUT = r"C:/EpiPrev/results/y2_public_rebuilt.json"
AA = set("ACDEFGHIKLMNPQRSTVWY")

epitopes = set()
n_nonaa = 0
with open(IEDB, encoding="utf-8", errors="replace") as f:
    it = itertools.islice(f, 1, None)  # skip group header
    for row in csv.reader(it):
        if not row:
            continue
        s = (row[2] if len(row) > 2 else "").strip()
        if not s:
            continue
        su = s.upper()
        if set(su) <= AA and len(su) >= 5:
            epitopes.add(su)
        else:
            n_nonaa += 1
print("IEDB epitope sequences (field idx 2):", len(epitopes), "non-AA rows:", n_nonaa)

r2p = {}
with open(R2P, encoding="utf-8") as f:
    next(f)
    for ln in f:
        a = ln.strip().split("\t")
        if len(a) >= 2: r2p[a[0]] = a[1]

exact = {rid for rid, pep in r2p.items() if pep in epitopes}
contained = {rid for rid, pep in r2p.items() if any(pep in e for e in epitopes)}
def sha(l): return hashlib.sha256("\n".join(sorted(l)).encode()).hexdigest()

res = {
  "n_iedb_epitopes": len(epitopes),
  "n_peds": len(r2p),
  "exact_match_rows": sorted(exact),
  "contained_rows": sorted(contained),
  "exact_sha256": sha(exact),
  "contained_sha256": sha(contained),
  "exact_rate": round(len(exact)/len(r2p), 5),
  "contained_rate": round(len(contained)/len(r2p), 5),
  "target_rate": 0.00409,
}
json.dump(res, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("exact rows:", len(exact), "rate:", res["exact_rate"])
print("contained rows:", len(contained), "rate:", res["contained_rate"])
print("exact IDs:", sorted(exact))
print("WROTE", OUT)