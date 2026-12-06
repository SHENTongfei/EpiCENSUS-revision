# -*- coding: utf-8 -*-
"""Launch VRC windows ankh embedding on GPU as a DETACHED eb_loop (forward-slash)."""
import subprocess, os
PY = r"C:/Users/TS/.conda/envs/EpiPrev/python.exe"
LOOP = r"C:/Users/TS/.agents/skills/embedding/scripts/eb_loop.py"
args = [PY.replace("\\", "/"), "-u", LOOP.replace("\\", "/"), "--mode", "gpu",
        "--config", r"C:/EpiPrev/code/eb_vrc_windows.json".replace("\\", "/"),
        "--tower", "ankh_base", "--dataset", "vrcwin"]
env = dict(os.environ); env["HF_HUB_OFFLINE"] = "1"
out = open(r"C:/EpiPrev/logs/eb_vrcwin_ankh.out", "ab")
err = open(r"C:/EpiPrev/logs/eb_vrcwin_ankh.err", "ab")
p = subprocess.Popen(args, creationflags=0x00000008 | 0x00000200,
                     stdout=out, stderr=err, env=env, close_fds=True)
print("launched vrcwin ankh pid=", p.pid)