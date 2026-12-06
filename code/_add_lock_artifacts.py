# -*- coding: utf-8 -*-
"""Build wildtype_groups.csv (id, wildtype_group) from test_row_ids (leading
token = wildtype group) and refresh all 4 split artifacts in split_locks.json."""
import json, os, csv, sys
sys.path.insert(0, r"C:\EpiPrev\code")
import _runtime_guard as rg

LOCK = r"C:/EpiPrev/results/split_locks.json"
SPD = r"C:/EpiPrev/data/splits"
lock = json.load(open(LOCK, encoding="utf-8"))
ids = lock["frozen_id_lists"]["test_row_ids"]
with open(os.path.join(SPD, "wildtype_groups.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "wildtype_group"])
    for rid in ids:
        w.writerow([rid, rid.split("_")[0]])
print("wildtype_groups.csv written, rows", len(ids))

arts = {}
for name in ["test.csv", "train_balanced.csv", "train_full.csv", "wildtype_groups.csv"]:
    p = os.path.join(SPD, name)
    arts[name] = {"rows": sum(1 for _ in open(p)) - 1, "sha256": rg.sha256_file(p)}
lock["artifacts"] = arts
json.dump(lock, open(LOCK, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("LOCK_ARTIFACTS", {k: v["rows"] for k, v in arts.items()})
print("DONE")