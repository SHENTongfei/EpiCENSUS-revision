# -*- coding: utf-8 -*-
import psutil
n = 0
for p in psutil.process_iter(['name','cmdline','memory_info']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        if 'eb_engine' in cl or 'eb_loop' in cl:
            mi = p.info['memory_info']
            print("pid=%d rss=%.0fMB %s" % (p.info['pid'],
                  (mi.rss/2**20 if mi else -1), cl[-60:]))
            n += 1
    except: pass
cpu = psutil.cpu_percent(interval=2)
print("EB procs=%d  CPU=%.0f%%" % (n, cpu))