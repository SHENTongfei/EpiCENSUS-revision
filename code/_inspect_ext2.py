# -*- coding: utf-8 -*-
"""Inspect external-2 candidates (MyImmunity/PV2T/SISCAPA) via osf_names map."""
import os

MAP = r"C:/EpiPrev/logs/osf_names.txt"
OSF = r"C:/EpiPrev/data/raw/osf_6ht43"
short2name = {}
for ln in open(MAP, encoding="utf-8", errors="replace"):
    ln = ln.strip()
    if not ln or "\t" not in ln and " " not in ln: continue
    parts = ln.replace("\t", " ").split(None, 1)
    if len(parts) == 2:
        short2name[parts[0].strip()] = parts[1].strip()

print("map entries:", len(short2name))
want = ["MyImmunity", "PV2T", "SISCAPA", "TBprog"]
for sid, name in short2name.items():
    if any(w.lower() in name.lower() for w in want):
        p = os.path.join(OSF, sid)
        sz = os.path.getsize(p) if os.path.exists(p) else -1
        print("%-42s %10d B  %s" % (name, sz, sid))

print("\n== header probe ==")
for sid, name in short2name.items():
    if any(w.lower() in name.lower() for w in want) and os.path.exists(os.path.join(OSF, sid)):
        p = os.path.join(OSF, sid)
        with open(p, "rb") as f:
            head = f.read(400)
        printable = "".join(chr(b) if 32 <= b < 127 else "." for b in head[:200])
        print("--- %s (%s) ---" % (name, sid))
        print("   ", printable[:190])