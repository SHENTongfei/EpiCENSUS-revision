# -*- coding: utf-8 -*-
"""环境盘点：列出 conda envs 与关键环境体量，结果落盘（避免前台超时）。"""
import os, json, sys, shutil

OUT = r"C:\EpiPrev\logs\env_inventory.json"

def dir_size(d, cap_sec=None):
    n = 0
    sz = 0
    for r, ds, fs in os.walk(d):
        for f in fs:
            try:
                sz += os.path.getsize(os.path.join(r, f))
                n += 1
            except Exception:
                pass
    return n, sz

res = {"envs_root": r"C:\Users\TS\.conda\envs", "envs": [], "other": []}

base = r"C:\Users\TS\.conda\envs"
if os.path.isdir(base):
    for n in sorted(os.listdir(base)):
        p = os.path.join(base, n)
        rec = {"name": n, "path": p}
        if os.path.isdir(p):
            nf, sz = dir_size(p)
            rec.update({
                "type": "dir",
                "files": nf,
                "bytes": sz,
                "gib": round(sz / 2**30, 2),
                "is_conda_env": os.path.isfile(os.path.join(p, "python.exe")),
            })
        else:
            rec.update({"type": "file", "bytes": os.path.getsize(p), "gib": 0})
        res["envs"].append(rec)

# 其他可能相关的环境根
for extra in [r"C:\Users\TS\.conda", r"C:\ProgramData\Anaconda3\envs", r"C:\ProgramData\miniconda3\envs"]:
    if os.path.isdir(extra):
        res["other"].append({"path": extra, "entries": sorted(os.listdir(extra))})

t, u, f = shutil.disk_usage("C:\\")
res["disk_c"] = {"total_gib": round(t / 2**30, 2), "used_gib": round(u / 2**30, 2), "free_gib": round(f / 2**30, 2)}

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(res, fh, ensure_ascii=False, indent=1)

print("DONE ->", OUT)
for e in res["envs"]:
    print("%-24s %-5s %8s files %8.2f GiB  conda=%s" % (
        e["name"], e["type"], e.get("files", "-"), e.get("gib", 0), e.get("is_conda_env", "-")))
print("disk:", res["disk_c"])
