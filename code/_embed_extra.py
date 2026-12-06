# -*- coding: utf-8 -*-
"""GPU-embed VRC + hfc with esm2_3B and esm2_8M (the 2 missing EB-compatible towers)."""
import subprocess, os

PY = "C:/Users/TS/.conda/envs/EpiPrev/python.exe"
LOOP = "C:/Users/TS/.agents/skills/embedding/scripts/eb_loop.py"

jobs = [
    ("VRC_esm2_3B+8M", "C:/EpiPrev/code/eb_vrc_extra.json", "vrc"),
    ("hfc_esm2_3B+8M", "C:/EpiPrev/code/eb_hfc_extra2.json", "hfc"),
]
env = dict(os.environ); env["HF_HUB_OFFLINE"] = "1"
for tag, cfg, ds in jobs:
    print("=== GPU embed %s ===" % tag)
    r = subprocess.run([PY, "-u", LOOP, "--mode", "gpu", "--config", cfg, "--dataset", ds],
                       env=env, timeout=3600,
                       stdout=open("C:/EpiPrev/logs/eb_%s_gpu.out" % tag, "ab"),
                       stderr=subprocess.STDOUT)
    print("  exit=%d" % r.returncode)
print("DONE")