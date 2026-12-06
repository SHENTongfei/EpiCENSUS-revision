# -*- coding: utf-8 -*-
"""快速测量指定目录体积，增量落盘（可中途读取）。"""
import os, json, sys, time

TARGETS = [r"C:\Users\TS\.conda\envs\plm_master",
           r"C:\Users\TS\.conda\envs\ribefusion_l1"]
OUT = r"C:\EpiPrev\logs\env_size_probe.txt"

with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("start %s\n" % time.strftime("%H:%M:%S"))
    fh.flush()
    for t in TARGETS:
        n = 0
        sz = 0
        t0 = time.time()
        for r, ds, fs in os.walk(t):
            for f in fs:
                try:
                    sz += os.path.getsize(os.path.join(r, f))
                    n += 1
                except Exception:
                    pass
            if n % 5000 < len(fs):
                fh.write("  ... %s n=%d %.2f GiB (%.0fs)\n" % (os.path.basename(t), n, sz / 2**30, time.time() - t0))
                fh.flush()
        fh.write("RESULT %s | files=%d | bytes=%d | %.2f GiB | %.0fs\n"
                 % (t, n, sz, sz / 2**30, time.time() - t0))
        fh.flush()
    fh.write("done %s\n" % time.strftime("%H:%M:%S"))
print("OK")
