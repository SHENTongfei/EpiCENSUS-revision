# -*- coding: utf-8 -*-
"""Inspect EB output format; build row-level embeddings for EB towers and
benchmark each single tower on balanced->test (screening, no-fusion yet)."""
import os, json, csv
import numpy as np

EB = r"C:/EpiPrev/data/peds_15mer/eb_embeddings/peds"
ROW_EMB = r"C:/EpiPrev/data/row_embeddings"
R2P = r"C:/EpiPrev/data/processed/row2peptide.tsv"
LAB = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata/peds_labels_15mer.csv"
SPL = r"C:/EpiPrev/data/splits"
os.makedirs(ROW_EMB, exist_ok=True)

towers = ["esm2_150M", "esm2_35M", "esm2_650M", "prot_bert", "ankh_base", "esm2_8M"]
print("== EB output format ==")
for t in towers:
    d = os.path.join(EB, t)
    if not os.path.exists(os.path.join(d, "embeddings.npz")):
        print(t, "MISSING"); continue
    z = np.load(os.path.join(d, "embeddings.npz"), allow_pickle=False)
    print(t, "keys=%s" % list(z.keys()), end=" ")
    a = z[list(z.keys())[0]]
    print("shape=%s dtype=%s" % (a.shape, a.dtype))
    print("meta:", json.dumps(json.load(open(os.path.join(d, "meta.json"))), ensure_ascii=False)[:160])