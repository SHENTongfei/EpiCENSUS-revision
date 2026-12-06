# -*- coding: utf-8 -*-
"""测量 .conda\envs 下全部环境体积，增量落盘。"""
import os, time, json

BASE = r"C:\Users\TS\.conda\envs"
OUT = r"C:\EpiPrev\logs\env_sizes.txt"
RES = r"C:\EpiPrev\logs\env_sizes.json"

envs = sorted([n for n in os.listdir(BASE) if os.path.isdir(os.path.join(BASE, n))])
rows = []
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write("start %s\ntotal envs = %d\n" % (time.strftime("%H:%M:%S"), len(envs)))
    fh.flush()
    for n in envs:
        p = os.path.join(BASE, n)
        nf = 0
        sz = 0
        t0 = time.time()
        try:
            for r, ds, fs in os.walk(p):
                for f in fs:
                    try:
                        sz += os.path.getsize(os.path.join(r, f))
                        nf += 1
                    except Exception:
                        pass
        except Exception as e:
            fh.write("ERR %s %s\n" % (n, e))
        has_py = os.path.isfile(os.path.join(p, "python.exe"))
        has_meta = os.path.isdir(os.path.join(p, "conda-meta"))
        row = {"name": n, "path": p, "files": nf, "bytes": sz,
               "gib": round(sz / 2**30, 2), "python_exe": has_py,
               "conda_meta": has_meta, "sec": round(time.time() - t0)}
        rows.append(row)
        fh.write("%-30s %7d files %8.2f GiB  py=%-5s conda_meta=%-5s %ds\n"
                 % (n, nf, row["gib"], has_py, has_meta, row["sec"]))
        fh.flush()
        with open(RES, "w", encoding="utf-8") as j:
            json.dump(rows, j, ensure_ascii=False, indent=1)
    fh.write("done %s\n" % time.strftime("%H:%M:%S"))
print("OK ->", OUT)
