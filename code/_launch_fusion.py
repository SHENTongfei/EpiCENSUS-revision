# -*- coding: utf-8 -*-
"""Launch GPU fusion_v1 detached."""
import subprocess, os
PY = r"C:/Users/TS/.conda/envs/EpiPrev/python.exe"
args = [PY, "-u", r"C:/EpiPrev/code/_fusion_v1.py"]
env = dict(os.environ); env["HF_HUB_OFFLINE"] = "1"
out = open(r"C:/EpiPrev/logs/fusion_v1_gpu.out", "ab")
err = open(r"C:/EpiPrev/logs/fusion_v1_gpu.err", "ab")
p = subprocess.Popen(args, creationflags=0x00000008 | 0x00000200,
                     stdout=out, stderr=err, env=env, close_fds=True)
print("launched fusion_v1 GPU pid=", p.pid)