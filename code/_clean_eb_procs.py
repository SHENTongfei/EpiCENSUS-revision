# -*- coding: utf-8 -*-
"""Kill my broken eb_guard (12716) + any orphan my eb_loop/eb_engine, so the
path-fix relaunch has a clean single-writer field. Only touches OUR cmdlines."""
import psutil

MINE = ("eb_guard", "eb_loop.py", "eb_engine.py", "multilen", "eb_vrc", "eb_peds", "eb_multilen")
killed = []
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        nm = (p.info['name'] or '').lower()
        if nm.startswith('python') and 'EpiPrev' in cl and any(m in cl for m in MINE):
            p.terminate(); killed.append(p.info['pid'])
    except Exception:
        pass
print("killed my EB procs:", killed)
import time
for pid in killed:
    try: psutil.Process(pid).wait(timeout=5)
    except Exception: pass
print("cleanup done")