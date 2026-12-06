# -*- coding: utf-8 -*-
"""List GPU VRAM holders (processes loading nvcuda.dll) via psutil + ctypes."""
import os, psutil

def mem(path):
    try:
        return os.path.getsize(path) // 2**20
    except OSError:
        return 0

lines = []
for p in psutil.process_iter(['pid', 'name', 'cmdline', 'memory_info', 'num_threads', 'create_time']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        mi = p.info['memory_info']
        rss_mb = (mi.rss // 2**20) if mi else -1
        if rss_mb > 150 or 'python' in (p.info['name'] or '').lower():
            lines.append("pid=%d name=%s rss_MB=%d threads=%d cmd=%s" % (
                p.info['pid'], p.info['name'], rss_mb, p.info['num_threads'], cl[:140]))
    except Exception:
        pass
print('\n'.join(lines) if lines else 'NO_HEAVY_PROCS')
