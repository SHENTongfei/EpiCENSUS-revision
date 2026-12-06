# -*- coding: utf-8 -*-
"""Inspect external validation peptide sources to reconstruct VRC/PV2T fastas."""
import csv, os, json

REPO = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data"
OUT = r"C:/EpiPrev/logs/external_fasta_recon.txt"
L = []
def p(s): L.append(str(s)); print(s)

# 1. validation_peptides.tsv
fp = os.path.join(REPO, "validation_peptides.tsv")
with open(fp, encoding="utf-8") as f:
    lines = f.readlines()
p("== validation_peptides.tsv ==")
p("lines=%d" % len(lines))
p("header=%r" % lines[0][:200])
for l in lines[1:4]:
    p("row=%r" % l[:200])

# 2. VRC csv counts + unique peptide part lengths
vc = os.path.join(REPO, "VRC_reactivity_validation.csv")
with open(vc, encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
p("== VRC_reactivity_validation.csv ==")
p("rows=%d cols=%s" % (len(rows), list(rows[0].keys())))
import collections
lens = collections.Counter()
for r in rows:
    uid = r["u_pep_id"]
    # peptide = after last '_'  (VirscanLar_001_<seq>)
    seq = uid.split("_", 2)[-1] if "_" in uid else uid
    lens[len(seq)] += 1
p("VRC seq-length histogram (top): %s" % dict(list(lens.most_common(8))))
uniq = {r["u_pep_id"].split("_",2)[-1] for r in rows}
p("VRC unique peptides=%d" % len(uniq))
mn = {c: sum(1 for r in rows if int(r.get("min 1 sample reactive","0"))) for c in []}
mn1 = sum(1 for r in rows if int(r.get("min 1 sample reactive","0")))
mn2 = sum(1 for r in rows if int(r.get("min 2 sample reactive","0")))
p("VRC positive (min>=1)=%d  (min>=2)=%d  of %d" % (mn1, mn2, len(rows)))

# 3. validation_peptide_probabilities.json
jp = os.path.join(REPO, "validation_peptide_probabilities.json")
p("== validation_peptide_probabilities.json ==")
try:
    d = json.load(open(jp, encoding="utf-8"))
    if isinstance(d, dict):
        ks = list(d.keys())[:3]; p("type=dict nkeys=%d sample=%r" % (len(d), ks))
        v = d[ks[0]]
        p("value_type=%r sample=%r" % (type(v).__name__, str(v)[:120]))
    elif isinstance(d, list):
        p("type=list n=%d first=%r" % (len(d), d[0] if d else None))
except Exception as e:
    p("json err: %r" % e)

open(OUT, "w", encoding="utf-8").write("\n".join(L))
print("WROTE", OUT)