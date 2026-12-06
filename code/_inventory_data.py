# -*- coding: utf-8 -*-
"""Inventory on-disk processed PhIP-Seq immunoprevalence datasets for the
epitope-immunoprevalence topic: verify presence + labels."""
import os, glob

def chk(p, note):
    e = "EXIST" if os.path.exists(p) else "MISS "
    print("%s %-9s %s" % (e, note, p))

chk(r"C:/EpiPrev/data/raw/osf_6ht43", "OSF dir")
chk(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", "hfc(PEDS training)")
chk(r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/VRC_reactivity_validation.csv", "VRC ext1")
chk(r"C:/EpiPrev_ABANDONED_20260918", "quarantine dir")
chk(r"C:/EpiPrev/data/external", "ext dir")

d = r"C:/EpiPrev/data/raw/osf_6ht43"
if os.path.isdir(d):
    fs = sorted(os.listdir(d))
    print("\nOSF 6ht43: %d files" % len(fs))
    # map semantic names for the key immunoprevalence tables we care about
    known = {
        "counts_annotated_MyImmunity.csv":"ext MyImmunity(counts)",
        "scores_MyImmunity.csv":"ext MyImmunity(scores)",
        "counts_annotated_TBprog.csv":"ext TBprog(counts)",
        "Zscores_TBprog.tsv":"ext TBprog(Z)",
        "Zscores_SISCAPA.tsv":"ext SISCAPA(Z)",
        "counts_annotated_SISCAPA.csv":"ext SISCAPA(counts)",
        "PV2Tannotation.csv":"ext PV2T(bridging)",
    }
    for f in fs:
        # find the real-name files by searching the osf_names mapping
        pass
print("\n--- full OSF file list (first 20) ---")
for f in sorted(os.listdir(d))[:20]:
    print("  ", f)