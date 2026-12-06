# -*- coding: utf-8 -*-
"""Probe headers of external-2 candidates by short ID."""
import os
OSF = r"C:/EpiPrev/data/raw/osf_6ht43"
cands = {
    "MyImmunity_counts": "63e0291a2781fc06850094f7",
    "SISCAPA_counts":    "63e029077d01870674bc48b8",
    "PV2Tannotation":    "63e0281078a62305dd99dae1",
    "TBprog_counts":     "63e0297278a62305dc99d911",
}
for name, sid in cands.items():
    p = os.path.join(OSF, sid)
    if not os.path.exists(p):
        print(name, "MISSING", p); continue
    with open(p, "rb") as f:
        head = f.read(500)
    printable = "".join(chr(b) if 32 <= b < 127 else ("\\n" if b == 10 else ".") for b in head)
    print("--- %s (%dB) ---" % (name, os.path.getsize(p)))
    print("   ", printable[:260])
    print()