# -*- coding: utf-8 -*-
"""PUA FIX: rebuild VRC external with TRUE protein sequences.
- join VRC_reactivity_validation.csv (Y) with validation_peptides.tsv (pep_aa + taxa) on u_pep_id
- mark rows whose peptide exactly equals a PEDS wildtype (transfer-overlap flag)
- write vrc2 fasta + npz (seqs, Y, taxa_genus, taxa_species, gene, product, u_pep_id, peds_overlap)
- write EB config for the 6 champion towers"""
import os, csv, json
import numpy as np

REPO = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data"
OUTD = r"C:/EpiPrev/data"
FA = os.path.join(OUTD, "vrc2_immunoprev.fasta")
NPZ = os.path.join(OUTD, "vrc2_immunoprev.npz")
CFG = r"C:/EpiPrev/code/eb_vrc2.json"

# PEDS wildtypes (for overlap flag)
wt = {}
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    if len(parts) >= 3 and parts[1] == "wildtype":
        wt.setdefault(parts[0], parts[2].upper())
wt_seqs = set(wt.values())
wt_of_seq = {v: k for k, v in wt.items()}

# Y source
rows = list(csv.DictReader(open(os.path.join(REPO, "VRC_reactivity_validation.csv"), encoding="utf-8")))
y_by_id = {r["u_pep_id"]: r for r in rows}

# annotated sequences
fh = open(os.path.join(REPO, "validation_peptides.tsv"), encoding="utf-8", errors="replace")
rdr = csv.reader(fh, delimiter="\t")
hdr = next(rdr)
ci = {n: i for i, n in enumerate(hdr)}
recs = []
for rr in rdr:
    uid = rr[ci["u_pep_id"]]
    pep = rr[ci["pep_aa"]].upper()
    yrow = y_by_id.get(uid)
    if yrow is None:
        continue
    rc = int(yrow["reactive samples"])
    total = max(int(rc), 1)
    total = 953  # cohort size as before
    Y = rc / total
    recs.append({"u_pep_id": uid, "seq": pep,
                 "genus": rr[ci["taxon_genus"]], "species": rr[ci["taxon_species"]],
                 "gene": rr[ci["gene_symbol"]], "product": rr[ci["product"]],
                 "Y": Y,
                 "peds_overlap": 1 if pep in wt_seqs else 0,
                 "peds_wt_id": wt_of_seq.get(pep, "")})
assert len(recs) == 7226, len(recs)
lens = [len(x["seq"]) for x in recs]
print("VRC2: n=%d len=%d-%d overlap_rows=%d" % (len(recs), min(lens), max(lens), sum(x["peds_overlap"] for x in recs)))
aa_ok = all(set(x["seq"]) <= set("ACDEFGHIKLMNPQRSTVWYBXZU") for x in recs)
print("all-protein-alphabet:", aa_ok)
print("genus top:", __import__("collections").Counter(x["genus"] for x in recs).most_common(8))

with open(FA, "w", encoding="utf-8") as fo:
    for i, x in enumerate(recs):
        fo.write(">vrc2_%d\n%s\n" % (i, x["seq"]))
np.savez(NPZ,
         seqs=np.array([x["seq"] for x in recs], dtype=object),
         Y=np.array([x["Y"] for x in recs], dtype=np.float32),
         genus=np.array([x["genus"] for x in recs], dtype=object),
         species=np.array([x["species"] for x in recs], dtype=object),
         gene=np.array([x["gene"] for x in recs], dtype=object),
         u_pep_id=np.array([x["u_pep_id"] for x in recs], dtype=object),
         peds_overlap=np.array([x["peds_overlap"] for x in recs], dtype=np.int64))
print("WROTE", FA, NPZ)

cfg = {
  "python": "C:/Users/TS/.conda/envs/EpiPrev/python.exe",
  "output_root": "C:/EpiPrev/data/vrc2_embeddings",
  "towers": {
    "prot_t5_xl": {"kind": "t5", "dim": 1024, "heads": 16, "weight": "C:/PLM/models/prot_t5_xl", "dtype": "bfloat16"},
    "esm2_650M":  {"kind": "esm", "dim": 1280, "heads": 20, "weight": "C:/PLM/models/esm2_650M", "dtype": "float16"},
    "esm2_150M":  {"kind": "esm", "dim": 640, "heads": 20, "weight": "C:/Users/TS/.cache/huggingface/hub/models--facebook--esm2_t30_150M_UR50D/snapshots/main", "dtype": "float16"},
    "esm2_35M":   {"kind": "esm", "dim": 480, "heads": 20, "weight": "C:/Users/TS/.cache/huggingface/hub/models--facebook--esm2_t12_35M_UR50D/snapshots/main", "dtype": "float16"},
    "ankh_base":  {"kind": "ankh", "dim": 768, "heads": 12, "weight": "C:/PLM/models/ankh_base", "dtype": "bfloat16"},
    "esm2_3B":    {"kind": "esm", "dim": 2560, "heads": 20, "weight": "C:/PLM/models/esm2_3B", "dtype": "float16"}
  },
  "datasets": {
    "vrc2": {"type": "fasta", "path": FA, "expected_rows": 7226}
  }
}
json.dump(cfg, open(CFG, "w"), indent=1)
print("WROTE", CFG)
