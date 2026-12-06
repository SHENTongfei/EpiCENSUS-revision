# -*- coding: utf-8 -*-
"""修正多文件数据集的 on_disk_check 匹配（按 osf_id / 文件名），并校正转录误差。"""
import json, os, datetime

ROOT = r"C:\EpiPrev"
P = os.path.join(ROOT, "REPRO_PARAMS.json")
INV = os.path.join(ROOT, "logs", "data_inventory.json")

d = json.load(open(P, encoding="utf-8"))
inv = json.load(open(INV, encoding="utf-8"))

by_id = {}
by_name = {}
for f in inv["files"]:
    if f.get("osf_short_id"):
        by_id.setdefault(f["osf_short_id"], f)
        by_name.setdefault(f.get("osf_filename"), f)

fixed_files = 0
missing = []
for ds in d["datasets"]:
    fs = ds.get("files")
    if not isinstance(fs, list):
        continue
    sub = []
    for fo in fs:
        if not isinstance(fo, dict):
            continue
        nm = fo.get("name")
        oid = fo.get("osf_id")
        hit = by_id.get(oid) or by_name.get(nm)
        # 名称兜底：inventory label 尾部匹配
        if hit is None:
            for f in inv["files"]:
                if f["label"].endswith(nm or "\0"):
                    hit = f
                    break
        entry = {"name": nm, "osf_id": oid}
        if hit:
            entry.update({
                "on_disk": hit["status"],
                "local_path": hit["path"],
                "bytes_measured": hit.get("bytes"),
                "lines_measured": hit.get("lines"),
                "md5_measured": hit.get("md5"),
            })
            if fo.get("bytes") and hit.get("bytes") and fo["bytes"] != hit["bytes"]:
                entry["bytes_corrected"] = {
                    "was": fo["bytes"], "now": hit["bytes"],
                    "note": "转录值与实测不符，以实测为准",
                }
                fo["bytes"] = hit["bytes"]
                fo["bytes_measured_correction"] = True
            fixed_files += 1
        else:
            entry["on_disk"] = "NOT_IN_INVENTORY"
            missing.append((ds["id"], nm))
        sub.append(entry)
    ds["on_disk_check"] = {
        "verified_at": "2026-09-11 00:40",
        "method": "按 osf_id / 文件名 与 logs/data_inventory.json 逐条对齐",
        "files": sub,
    }

# 顶层汇总
allst = []
for ds in d["datasets"]:
    oc = ds.get("on_disk_check") or {}
    if "files" in oc:
        allst += [x.get("on_disk") for x in oc["files"]]
    else:
        allst.append(oc.get("status"))
d["on_disk_snapshot"]["summary"]["dataset_entries_checked"] = len(allst)
d["on_disk_snapshot"]["summary"]["dataset_entries_exists"] = sum(1 for s in allst if s == "EXISTS")
d["on_disk_snapshot"]["summary"]["dataset_entries_not_in_inventory"] = sum(
    1 for s in allst if s == "NOT_IN_INVENTORY")

# 已补入 on_disk_snapshot 的新文件：PV2T_meta(第二份) 等
have = {f["path"] for f in d["on_disk_snapshot"]["files"]}
extra = [f for f in inv["files"] if f["path"] not in have]
for f in extra:
    d["on_disk_snapshot"]["files"].append(f)

cl = d.setdefault("changelog", [])
cl.append({
    "version": "v3.1",
    "at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    "changes": [
        "多文件数据集 on_disk_check 改为按 osf_id 对齐（%d 条已补齐）" % fixed_files,
        "on_disk_snapshot 纳入补充文件 %d 条" % len(extra),
        "数据集中转录误差以实测值校正（如 65donorZs.csv）",
    ],
})

json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("fixed_files =", fixed_files, " extra =", len(extra))
print("not-in-inventory:", missing)
print("bytes:", os.path.getsize(P))
