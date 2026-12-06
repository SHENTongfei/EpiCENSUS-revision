# -*- coding: utf-8 -*-
"""Launch VRC 2-tower embedding on CPU (professor: GPU reserved for others).
EB has built-in checkpoint-resume + adaptive batching (NT/EB discipline)."""
import subprocess, os
PY = "C:/Users/TS/.conda/envs/EpiPrev/python.exe"
LOOP = "C:/Users/TS/.agents/skills/embedding/scripts/eb_loop.py"
args = [PY, "-u", LOOP, "--mode", "cpu",
        "--config", "C:/EpiPrev/code/eb_vrc_prev.json",
        "--dataset", "vrc"]
env = dict(os.environ); env["HF_HUB_OFFLINE"] = "1"
out = open(r"C:/EpiPrev/logs/eb_vrc_prev_cpu.out", "ab")
err = open(r"C:/EpiPrev/logs/eb_vrc_prev_cpu.err", "ab")
p = subprocess.Popen(args, creationflags=0x00000008 | 0x00000200,
                     stdout=out, stderr=err, env=env, close_fds=True)
print("launched VRC cpu embed pid=", p.pid)