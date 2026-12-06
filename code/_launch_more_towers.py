# -*- coding: utf-8 -*-
"""Launch additional tower embeddings for VRC+MyImm (3 towers x 2 datasets = 6 tasks)."""
import subprocess, os
PY = "C:/Users/TS/.conda/envs/EpiPrev/python.exe"
LOOP = "C:/Users/TS/.agents/skills/embedding/scripts/eb_loop.py"

jobs = []
for tower in ["esm2_150M","esm2_35M","ankh_base"]:
    for dset in ["vrc","myimm"]:
        jobs.append((tower, dset))

env = dict(os.environ); env["HF_HUB_OFFLINE"] = "1"
pids = []
for tower, dset in jobs:
    args = [PY, "-u", LOOP, "--mode", "cpu",
            "--config", "C:/EpiPrev/code/eb_more_towers.json",
            "--tower", tower, "--dataset", dset]
    out = open(r"C:/EpiPrev/logs/eb_more_%s_%s.out" % (tower,dset), "ab")
    err = open(r"C:/EpiPrev/logs/eb_more_%s_%s.err" % (tower,dset), "ab")
    p = subprocess.Popen(args, creationflags=0x00000008 | 0x00000200,
                         stdout=out, stderr=err, env=env, close_fds=True)
    pids.append(p.pid)
    print("launched %s/%s pid=%d" % (tower,dset,p.pid))
print("ALL %d LAUNCHED" % len(jobs))