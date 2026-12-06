# -*- coding: utf-8 -*-
"""Detached launcher for EB guarded jobs (survives session restarts).
Per DSR H50: subprocess.Popen(..., DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP).
Each job = eb_guard.py (auto-restart watchdog) wrapping one eb_loop command."""
import subprocess, os, sys

PY = r"C:\Users\TS\.conda\envs\EpiPrev\python.exe"
GUARD = r"C:\Users\TS\.agents\skills\embedding\scripts\eb_guard.py"
LOOP = r"C:\Users\TS\.agents\skills\embedding\scripts\eb_loop.py"
LOGD = r"C:\EpiPrev\logs"
os.makedirs(LOGD, exist_ok=True)

JOBS = [
    # (name, extra_env, loop_args)
    ("ml_ankh_gpu", {"HF_HUB_OFFLINE": "1"},
     ["--mode", "gpu", "--config", r"C:\EpiPrev\code\eb_multilen_towers.json",
      "--tower", "ankh_base", "--dataset", "multilen"]),
    ("ml_e650_cpu", {"HF_HUB_OFFLINE": "1"},
     ["--mode", "cpu", "--config", r"C:\EpiPrev\code\eb_multilen_towers.json",
      "--tower", "esm2_650M", "--dataset", "multilen"]),
    ("vrc_e650_cpu", {"HF_HUB_OFFLINE": "1"},
     ["--mode", "cpu", "--config", r"C:\EpiPrev\code\eb_vrc_towers.json",
      "--tower", "esm2_650M", "--dataset", "vrc"]),
]

DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200

for name, env_extra, args in JOBS:
    loop_cmd = '"%s" -u "%s" %s' % (PY, LOOP, " ".join('"%s"' % a if " " in a else a for a in args))
    env = dict(os.environ); env.update(env_extra)
    out_log = open(os.path.join(LOGD, "guard_%s.out" % name), "ab")
    err_log = open(os.path.join(LOGD, "guard_%s.err" % name), "ab")
    p = subprocess.Popen(
        [PY, "-X", "utf8", GUARD, "--killold", "--loop", loop_cmd],
        creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
        stdout=out_log, stderr=err_log, env=env, close_fds=True)
    print("launched %s guard pid=%s loop=%s" % (name, p.pid, loop_cmd[:100]))
print("ALL LAUNCHED")