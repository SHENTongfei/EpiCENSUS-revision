# -*- coding: utf-8 -*-
"""SAFE cleanup: kill ONLY EpiPrev project processes (eb_loop/eb_engine/
eb_guard + my EpiPrev python). NEVER touches plm_master/PIACE processes.
Then report what's still running (should be only PIACE + system)."""
import psutil, time

MY_MARKERS = ("EpiPrev", "eb_loop.py", "eb_engine.py", "eb_guard.py",
              "multilen", "eb_vrc", "eb_peds", "eb_multilen", "windows15",
              "_relaunch", "_launch", "_clean", "_deep_status", "_tail")
killed, errors = [], []
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        nm = (p.info['name'] or '').lower()
        if not nm.startswith('python'):
            continue
        is_epiprev = 'EpiPrev' in cl
        is_my_eb = any(m in cl for m in MY_MARKERS)
        if is_epiprev or is_my_eb:
            p.terminate(); killed.append(p.info['pid'])
    except Exception as e:
        errors.append(str(e))
time.sleep(3)
# also force-kill any survivors
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        if 'EpiPrev' in cl and 'python' in (p.info['name'] or '').lower():
            p.kill(); killed.append(p.info['pid'])
    except Exception:
        pass

print("killed (EpiPrev/mine):", killed)
print("errors:", errors[:5])

# report survivors (should be PIACE/plm_master + system)
surv = []
for p in psutil.process_iter(['pid', 'name', 'cmdline']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        nm = (p.info['name'] or '').lower()
        if nm.startswith('python') and 'EpiPrev' not in cl:
            surv.append((p.info['pid'], cl[:90]))
    except Exception:
        pass
print("non-EpiPrev python survivors (should be PIACE only):")
for pid, cl in surv:
    print("  pid=%d %s" % (pid, cl))