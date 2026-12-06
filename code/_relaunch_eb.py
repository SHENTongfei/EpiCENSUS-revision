# -*- coding: utf-8 -*-
"""Relaunch 3 EB embedding jobs as DETACHED eb_loop processes (survive session).
FIX: all paths forward-slash so any future shlex.split won't eat backslashes.
Jobs: (name, mode, config, tower, dataset). Each writes its own out dir."""
import subprocess, os, sys

PY = r"C:/Users/TS/.conda/envs/EpiPrev/python.exe"
LOOP = r"C:/Users/TS/.agents/skills/embedding/scripts/eb_loop.py"
LOGD = r"C:/EpiPrev/logs"
os.makedirs(LOGD, exist_ok=True)

JOBS = [
    ("ml_ankh_gpu", "gpu", r"C:/EpiPrev/code/eb_multilen_towers.json", "ankh_base", "multilen"),
    ("ml_e650_cpu", "cpu", r"C:/EpiPrev/code/eb_multilen_towers.json", "esm2_650M", "multilen"),
    ("vrc_e650_cpu", "cpu", r"C:/EpiPrev/code/eb_vrc_towers.json", "esm2_650M", "vrc"),
]
DETACHED = 0x00000008
NEWGRP = 0x00000200

for name, mode, cfg, tower, dset in JOBS:
    # forward-slash everywhere
    args = [PY.replace("\\", "/"), "-u", LOOP.replace("\\", "/"),
            "--mode", mode, "--config", cfg.replace("\\", "/"),
            "--tower", tower, "--dataset", dset]
    env = dict(os.environ); env["HF_HUB_OFFLINE"] = "1"
    out = open(os.path.join(LOGD, "eb_%s.out" % name), "ab")
    err = open(os.path.join(LOGD, "eb_%s.err" % name), "ab")
    p = subprocess.Popen(args, creationflags=DETACHED | NEWGRP, stdout=out,
                         stderr=err, env=env, close_fds=True)
    print("launched %s pid=%d mode=%s tower=%s dataset=%s" % (name, p.pid, mode, tower, dset))
print("ALL 3 LAUNCHED (forward-slash, detached)")