# -*- coding: utf-8 -*-
"""Launch hfc multi-tower PLM embedding on GPU (DETACHED, forward-slash paths).
Towers: ankh, esm2_650M, esm2_150M, esm2_35M, prot_bert, prot_t5_xl."""
import subprocess, os
PY = r"C:/Users/TS/.conda/envs/EpiPrev/python.exe"
LOOP = r"C:/Users/TS/.agents/skills/embedding/scripts/eb_loop.py"
args = [PY.replace("\\","/"), "-u", LOOP.replace("\\","/"), "--mode", "gpu",
        "--config", r"C:/EpiPrev/code/eb_hfc_towers.json".replace("\\","/"),
        "--dataset", "hfc"]
env = dict(os.environ); env["HF_HUB_OFFLINE"]="1"
out=open(r"C:/EpiPrev/logs/eb_hfc.out","ab"); err=open(r"C:/EpiPrev/logs/eb_hfc.err","ab")
p=subprocess.Popen(args, creationflags=0x00000008|0x00000200, stdout=out, stderr=err, env=env, close_fds=True)
print("launched hfc embed pid=",p.pid, "towers=", args)