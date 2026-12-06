# -*- coding: utf-8 -*-
"""SAFELY kill only MY EpiPrev compute processes (eb_guard/eb_loop/eb_engine,
my extract/_* scripts, window embedding). NEVER touch plm_master (PIACE) or
any non-EpiPrev python. Then report what's left running."""
import psutil, time

MINE_MARK = ("EpiPrev",)   # my conda env appears in cmdline for my launchers
MY_SCRIPTS = ("eb_guard.py", "eb_loop.py", "eb_engine.py", "extract_peds_embeds.py",
              "extract_external_embeds.py", "eb_multilen", "eb_vrc", "eb_peds",
              "_multilen", "_ext1", "_build_vrc", "_launch", "trigger_post_embeds.py")
killed, kept = [], []
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        nm = (p.info['name'] or '').lower()
        if not nm.startswith('python'):
            continue
        if 'EpiPrev' in cl and any(s in cl for s in MY_SCRIPTS):
            p.terminate(); killed.append((p.info['pid'], cl[:90]))
        else:
            kept.append((p.info['pid'], cl[:70]))
    except Exception:
        pass
print("== KILLED (my EpiPrev) ==")
for pid, cl in killed: print("  pid=%d %s" % (pid, cl))
print("== KEPT (other projects / PIACE) ==")
for pid, cl in kept: print("  pid=%d %s" % (pid, cl))
for pid, _ in killed:
    try: psutil.Process(pid).wait(timeout=5)
    except Exception: pass
print("cleanup done: killed=%d kept=%d" % (len(killed), len(kept)))