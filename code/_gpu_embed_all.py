# -*- coding: utf-8 -*-
"""GPU-embed VRC 4 towers + MyImm 4 towers sequentially. All GPU, no CPU."""
import subprocess, os, sys

PY = "C:/Users/TS/.conda/envs/EpiPrev/python.exe"
LOOP = "C:/Users/TS/.agents/skills/embedding/scripts/eb_loop.py"

jobs = [
    ("VRC", "C:/EpiPrev/code/eb_vrc_4towers.json", "vrc", r"C:/EpiPrev/logs/eb_vrc4t_gpu.out"),
    ("MyImm", "C:/EpiPrev/code/eb_myimm_4towers.json", "myimm", r"C:/EpiPrev/logs/eb_myimm4t_gpu.out"),
]

for tag, cfg, ds, logf in jobs:
    print("=== embedding %s (GPU) ===" % tag)
    env = dict(os.environ); env["HF_HUB_OFFLINE"] = "1"
    r = subprocess.run([PY, "-u", LOOP, "--mode", "gpu", "--config", cfg, "--dataset", ds],
                       env=env, capture_output=False, timeout=3600,
                       stdout=open(logf, "ab"), stderr=subprocess.STDOUT)
    print("  exit=%d" % r.returncode)

print("ALL GPU EMBEDDING DONE")