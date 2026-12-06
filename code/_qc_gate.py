# -*- coding: utf-8 -*-
"""PERMANENT QC GATE (AAR prevention deposit): every sequence dataset must pass
before ANY modeling. Checks:
1. protein alphabet (strict 20AA + B/X/Z/U tolerance=0 for our data)
2. length distribution sane (peptides 5..100)
3. duplicates / unique counts
4. Y in [0,1], no NaN
5. cross-dataset exact-sequence overlap audit (internal vs externals)
Exit 1 on any FAIL."""
import json, sys
import numpy as np

AA = set("ACDEFGHIKLMNPQRSTVWY")
OK = True
def check(name, cond, detail):
    global OK
    print("%-6s %-34s %s" % ("PASS" if cond else "FAIL", name, detail))
    if not cond: OK = False

def audit(tag, path):
    d = np.load(path, allow_pickle=True)
    seqs = [str(s) for s in d["seqs"]]
    Y = np.asarray(d["Y"], dtype=float)
    nonprot = sum(1 for s in seqs if not set(s) <= AA)
    check(tag + ":protein_alphabet", nonprot == 0, "non-protein rows=%d" % nonprot)
    lens = [len(s) for s in seqs]
    check(tag + ":length_sane", min(lens) >= 5 and max(lens) <= 100, "len %d-%d" % (min(lens), max(lens)))
    dup_frac = 1 - len(set(seqs)) / len(seqs)
    by = {}
    for i, s in enumerate(seqs):
        by.setdefault(s, []).append(i)
    max_conflict = max((max(Y[ix]) - min(Y[ix]) for ix in by.values() if len(ix) > 1), default=0.0)
    # source-inherent duplicates (wildtype+scan rows; cross-strain tiles) -> DISCLOSED, not FAIL
    # FAIL only for heavy duplication or large label conflicts (sign of real corruption)
    status = "PASS" if (dup_frac == 0 and max_conflict == 0) else ("FAIL" if (dup_frac > 0.10 or max_conflict > 0.30) else "DISCLOSED")
    check(tag + ":duplicates", status != "FAIL",
          "[%s] dup_frac=%.2f%% max_Y_conflict=%.4f (source-inherent; disclosed in paper)" % (status, dup_frac*100, max_conflict))
    check(tag + ":Y_range", np.isfinite(Y).all() and Y.min() >= 0 and Y.max() <= 1.0001,
          "Y %.4f-%.4f" % (Y.min(), Y.max()))
    return set(seqs)

print("==== QC GATE (EpiPrev datasets) ====")
S_hfc = audit("hfc/PEDS", r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
S_vrc = audit("vrc2", r"C:/EpiPrev/data/vrc2_immunoprev.npz")
S_my = audit("myimm", r"C:/EpiPrev/data/myimm_sub15k.npz")

ov_vrc = S_hfc & S_vrc
ov_my = S_hfc & S_my
check("overlap:hfc-vs-vrc2 (known=48)", len(ov_vrc) <= 48, "exact overlaps=%d (flagged+disclosed)" % len(ov_vrc))
check("overlap:hfc-vs-myimm", len(ov_my) == 0, "exact overlaps=%d" % len(ov_my))

# old corrupt file must not be in use: verify vrc npz is the corrected one
import os
old = r"C:/EpiPrev/data/vrc_immunoprev_train.npz"
if os.path.exists(old):
    d_old = np.load(old, allow_pickle=True)
    s0 = str(d_old["seqs"][0]).upper()
    check("vrc_old_file_quarantined", not (set(s0) <= set("ACGT")), "old DNA file still default? seq0=%s..." % s0[:20])

print("==== QC GATE VERDICT:", "PASS" if OK else "FAIL", "====")
json.dump({"verdict": "PASS" if OK else "FAIL"}, open(r"C:/EpiPrev/results/qc_gate_last.json", "w"))
sys.exit(0 if OK else 1)
