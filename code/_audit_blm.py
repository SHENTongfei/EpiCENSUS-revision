# -*- coding: utf-8 -*-
"""Audit all BLM tower weights on disk (protein PLMs + DNA dnabert2 + biobert).
Report which have real weights vs empty/missing, before downloading anything."""
import os

towers = {
    # protein PLMs (complete list)
    "prot_t5_xl": r"C:/PLM/models/prot_t5_xl",
    "prot_bert":  r"C:/PLM/models/prot_bert",
    "esm2_8M":    r"C:/Users/TS/.cache/huggingface/hub/models--facebook--esm2_t6_8M_UR50D",
    "esm2_35M":   r"C:/Users/TS/.cache/huggingface/hub/models--facebook--esm2_t12_35M_UR50D",
    "esm2_150M":  r"C:/Users/TS/.cache/huggingface/hub/models--facebook--esm2_t30_150M_UR50D",
    "esm2_650M":  r"C:/PLM/models/esm2_650M",
    "esm2_3B":    r"C:/PLM/models/esm2_3B",
    "esm_c_600M": r"C:/Users/TS/.cache/huggingface/hub/models--EvolutionaryScale--esmc-600m-2024-12",
    "esm3_sm":    r"C:/PLM/models/esm3_sm",
    "ankh_base":  r"C:/PLM/models/ankh_base",
    "protgpt2":   r"C:/PLM/models/protgpt2",
    "biobert_protein": r"C:/PLM/models/biobert_protein",
    # DNA (foreign)
    "dnabert2":   r"C:/Users/TS/.cache/huggingface/hub/models--zhihan1996--DNABERT-2-117M",
}

def dir_info(p):
    n = 0; tot = 0
    for r, d, fs in os.walk(p):
        for f in fs:
            try:
                tot += os.path.getsize(os.path.join(r, f)); n += 1
            except OSError:
                pass
    return n, tot

for name, p in towers.items():
    if not os.path.isdir(p):
        print("%-16s  MISSING-DIR  %s" % (name, p)); continue
    n, tot = dir_info(p)
    gb = tot / 2**30
    big = max(tot, 1) > 20 * 2**20  # >20MB of weight-ish files
    print("%-16s  %6.2f GB  %6d files  %s" % (name, gb, n, ("OK(weights)" if big else "EMPTY")))