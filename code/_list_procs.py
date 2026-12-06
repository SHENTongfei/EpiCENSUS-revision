# -*- coding: utf-8 -*-
"""List python processes with cmdline to identify EB/other instances."""
import psutil
for p in psutil.process_iter(['pid','name','cmdline','memory_info']):
    try:
        cl = ' '.join(p.info['cmdline'] or [])
        mi = p.info['memory_info']
        if 'python' in (p.info['name'] or '').lower() and 'EpiPrev' in cl or 'eb_' in cl or 'multilen' in cl or 'plm_master' in cl:
            print("pid=%d rss_MB=%.0f %s" % (p.info['pid'], (mi.rss/2**20) if mi else -1, cl[:150]))
    except Exception:
        pass