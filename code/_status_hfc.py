# -*- coding: utf-8 -*-
"""Check hfc embedding status (both main + extra passes) + EB processes."""
import os, glob, psutil, time

print("== EB processes ==")
for p in psutil.process_iter(['pid','name','cmdline','cpu_percent','memory_info']):
    try:
        cl=' '.join(p.info['cmdline'] or [])
        if 'eb_loop' in cl or 'eb_engine' in cl:
            mi=p.info['memory_info']
            print("pid=%d cpu=%.0f%% rss=%.0fMB %s"%(p.info['pid'],p.cpu_percent() or 0,
                  (mi.rss/2**20 if mi else -1), cl[:110]))
    except Exception: pass

print("== hfc embeddings produced ==")
d=r"C:/EpiPrev/data/hfc_embeddings/hfc"
if os.path.isdir(d):
    for t in sorted(os.listdir(d)):
        npz=os.path.join(d,t,"embeddings.npz")
        ok=os.path.exists(npz)
        ckts=len(glob.glob(os.path.join(d,t,"rckpt_*.npy")))
        print("  %-14s npz=%s ckpts=%d"%(t, "YES" if ok else "no", ckts))
else:
    print("  (no hfc output dir)")