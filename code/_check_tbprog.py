# -*- coding: utf-8 -*-
"""Check TBprog data files readability."""
import os
OSF = r"C:/EpiPrev/data/raw/osf_6ht43"
files = {
    "Zscores_TBprog.tsv": "63e0298578a62305dd99dd78",
    "counts_annotated_TBprog.csv": "63e0297278a62305dc99d911",
}
for name, sid in files.items():
    p = os.path.join(OSF, sid)
    ok = os.path.exists(p)
    sz = os.path.getsize(p) if ok else 0
    print("%s exists=%s size=%d" % (name, ok, sz))
    if ok:
        f = open(p, "rb")
        head = f.read(400)
        f.close()
        printable = "".join(chr(b) if 32 <= b < 127 else ("|" if b == 10 else ".") for b in head)
        print("  head: %s" % printable[:280])
        print()