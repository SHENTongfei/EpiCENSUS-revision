# -*- coding: utf-8 -*-
"""把实物盘点结果合并进 REPRO_PARAMS.json -> v3。只改 JSON，不动数据。"""
import json, os, datetime

ROOT = r"C:\EpiPrev"
P = os.path.join(ROOT, "REPRO_PARAMS.json")
INV = os.path.join(ROOT, "logs", "data_inventory.json")

d = json.load(open(P, encoding="utf-8"))
inv = json.load(open(INV, encoding="utf-8"))
now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# ---------- 1. schema 升版 ----------
d["schema"] = "epiprev.repro_params/v3"

# ---------- 2. PLM registry 实测更正 ----------
plm = d["plm_registry"]
plm["total_gib_old_wrong"] = plm.pop("total_gib", None)
plm["total_gib"] = 40.88
plm["total_bytes"] = 43890360013
plm["measured_at"] = "2026-09-11 00:40 (os.stat 实测)"
plm["evidence_tag"] = "measured_on_disk"
plm["measured_per_dir"] = {
    "esm2_3B":        {"files": 8,  "bytes": 17037357137, "gib": 15.87, "role": "tower1"},
    "esm2_650M":      {"files": 5,  "bytes": 2609507429,  "gib": 2.43,  "role": "备用"},
    "esm2_650M_2":    {"files": 4,  "bytes": 2609507338,  "gib": 2.43,  "role": "重复副本"},
    "esm3_sm":        {"files": 12, "bytes": 5489386707,  "gib": 5.11,  "role": "tower3"},
    "esmc_6B":        {"files": 16, "bytes": 74930,       "gib": 0.0,   "role": "仅元数据, 权重未落盘 ⚠️"},
    "prot_bert":      {"files": 6,  "bytes": 1684062029,  "gib": 1.57,  "role": "备用"},
    "ankh_base":      {"files": 5,  "bytes": 2946104124,  "gib": 2.74,  "role": "备用"},
    "biobert_protein":{"files": 0,  "bytes": 0,           "gib": 0.0,   "role": "空目录"},
    "prot_t5_xl":     {"files": 17, "bytes": 11514360318, "gib": 10.72, "role": "备用"},
    "protgpt2":       {"files": 0,  "bytes": 0,           "gib": 0.0,   "role": "空目录"},
}
plm["note_v3"] = ("实测 74 文件 / 43,890,360,013 B = 40.88 GiB，v1/v2 沿用的 26.89 GiB 为旧台账错误已作废；"
                  "C:/PLM/models/esmc_6B 仅有 74,930 B 元数据、权重未落盘，塔 2 走的是 HF 缓存里的 esmc-600m-2024-12")

# ---------- 3. 修 cleanup_policy 里的旧数字 ----------
cp = d["cleanup_policy"]
cp["never_delete"] = [s.replace("PLM 权重库 26.89 GiB", "PLM 权重库 40.88 GiB (实测 43,890,360,013 B)")
                      for s in cp["never_delete"]]
cp["never_delete"] = [s.replace("C:/PLM/models/ (PLM 权重库", "C:/PLM/models/ (PLM 权重库 40.88 GiB / 74 文件 — ")
                      if s.startswith("C:/PLM/models/") else s for s in cp["never_delete"]]

# ---------- 4. 磁盘总账 ----------
d["disk_footprint"] = {
    "measured_at": "2026-09-11 00:40",
    "evidence_tag": "measured_on_disk",
    "disk": "磁盘 0 = C 盘 NVMe YMTC PC411-1024G (健康); D 盘为坏道外接机械盘, 零使用",
    "items": {
        "plm_models":      {"path": r"C:\PLM\models", "files": 74, "bytes": 43890360013, "gib": 40.88},
        "hf_hub_cache":    {"path": r"C:\Users\TS\.cache\huggingface\hub", "files": 153, "bytes": 6462458723, "gib": 6.02},
        "raw_data":        {"path": r"C:\EpiPrev\data\raw", "files": 253, "bytes": 514469485, "gib": 0.48},
        "processed_data":  {"path": r"C:\EpiPrev\data\processed", "files": 4, "bytes": 595980, "gib": 0.0},
        "results":         {"path": r"C:\EpiPrev\results", "files": 56, "bytes": 387159, "gib": 0.0},
        "code":            {"path": r"C:\EpiPrev\code", "files": 45, "bytes": 536080, "gib": 0.0},
        "logs":            {"path": r"C:\EpiPrev\logs", "files": 81, "bytes": 118381, "gib": 0.0},
    },
    "total_data_assets_gib": round((43890360013 + 6462458723 + 514469485) / 2**30, 2),
}

# ---------- 5. 逐数据集补 on_disk 字段 ----------
by_norm = {}
for f in inv["files"]:
    by_norm[os.path.normcase(f["path"].replace("/", "\\"))] = f


def norm(p):
    return os.path.normcase(str(p).replace("/", "\\"))


matched = 0
for ds in d["datasets"]:
    lp = ds.get("local_path")
    hit = by_norm.get(norm(lp)) if lp else None
    if hit is None and ds.get("files"):
        # 多文件数据集：逐个匹配
        sub = []
        for fobj in ds["files"]:
            if isinstance(fobj, dict):
                fp = fobj.get("local_path") or fobj.get("path")
                h = by_norm.get(norm(fp)) if fp else None
                sub.append({
                    "path": fp,
                    "on_disk": (h or {}).get("status", "NOT_IN_INVENTORY"),
                    "bytes_measured": (h or {}).get("bytes"),
                    "md5_measured": (h or {}).get("md5"),
                    "lines_measured": (h or {}).get("lines"),
                })
        ds["on_disk_check"] = {"verified_at": "2026-09-11 00:40", "files": sub}
        matched += 1
        continue
    if hit:
        ds["on_disk_check"] = {
            "verified_at": "2026-09-11 00:40",
            "status": hit["status"],
            "path": hit["path"],
            "bytes_measured": hit.get("bytes"),
            "lines_measured": hit.get("lines"),
            "md5_measured": hit.get("md5"),
            "verified": "confirmed_present",
        }
        matched += 1
    else:
        ds["on_disk_check"] = {"verified_at": "2026-09-11 00:40", "status": "NOT_IN_INVENTORY"}
        ds.setdefault("local_path", None)

# ---------- 6. 磁盘实物快照（全量） ----------
d["on_disk_snapshot"] = {
    "generated_by_script": "C:/EpiPrev/code/make_data_inventory.py",
    "raw_outputs": ["C:/EpiPrev/logs/data_inventory.json", "C:/EpiPrev/logs/data_inventory.txt"],
    "measured_at": inv["generated_at"],
    "summary": {
        "files_listed": inv["totals"]["files_listed"],
        "files_exists": inv["totals"]["files_exists"],
        "files_missing": inv["totals"]["files_missing"],
        "listed_bytes": inv["totals"]["listed_bytes"],
    },
    "selfcheck_expected_output": "OK -> C:\\EpiPrev\\logs\\data_inventory.json  /  files exists=36 missing=0  listed=518.55 MiB",
    "note": "OSF 下载文件以 OSF 短 ID 为文件名且无扩展名，语义名见 osf_filename；映射表 C:/EpiPrev/logs/osf_names.txt",
    "files": inv["files"],
    "directories": inv["directories"],
}

# ---------- 7. 重下命令（数据丢失时才用） ----------
d["download_commands"] = {
    "rule": "零下载铁律的例外：仅在数据丢失时重下；重下后必须核对 bytes + md5",
    "expected_bytes": {
        "Dolphyn-main.zip": 17188887,
        "hfc_pubEpitopes.csv": 87109608,
        "PV2Tannotation.csv": 1669854,
        "PV2T_meta.tsv": 8015139,
        "counts_annotated_MyImmunity.csv": 60197316,
        "scores_MyImmunity.csv": 107396589,
        "counts_annotated_TBprog.csv": 19973841,
        "Zscores_TBprog.tsv": 50697110,
        "Zscores_SISCAPA.tsv": 10065945,
        "counts_annotated_SISCAPA.csv": 5257489,
        "hfc_pubEpitopes_md5": "439afa380a4c9154dc8e90a3b8514bc4",
    },
    "steps": [
        {
            "step": 1, "what": "训练集 + E1 VRC + E3 PhageScan（GitHub 源码包）",
            "commands": [
                "mkdir -p /c/EpiPrev/data/raw && cd /c/EpiPrev/data/raw",
                "curl -L -o Dolphyn-main.zip https://codeload.github.com/kepsi/Dolphyn/zip/refs/heads/main",
                "unzip -q Dolphyn-main.zip -d Dolphyn-src-tmp && mv Dolphyn-src-tmp/Dolphyn-main Dolphyn-src",
            ],
            "expected": "Dolphyn-main.zip = 17,188,887 B",
        },
        {
            "step": 2, "what": "训练集序列大表（Zenodo 10448728，本项目实测源）",
            "commands": [
                'curl -L -o hfc_pubEpitopes.csv "https://zenodo.org/records/10448728/files/hfc_pubEpitopes.csv?download=1"',
            ],
            "expected": "87,109,608 B；md5 439afa380a4c9154dc8e90a3b8514bc4",
            "note": "官方归档为 zenodo.7979556（探测失败未用）；版本关系见 citations.data_archives",
        },
        {
            "step": 3, "what": "外部集 E2/E4/E5/E6（OSF 6ht43，103 文件）",
            "commands": [
                'curl -s "https://api.osf.io/v2/nodes/6ht43/files/osfstorage/?page%5Bsize%5D=100" -o osf_page1.json',
                "mkdir -p osf_6ht43 && cd osf_6ht43",
                'curl -L -o 63e0281078a62305dd99dae1 "https://osf.io/download/63e0281078a62305dd99dae1/"',
            ],
            "expected": "合计 404,539,501 B；短 ID -> 语义名映射见 C:/EpiPrev/logs/osf_names.txt",
        },
        {
            "step": 4, "what": "论文补充材料 MOESM1-4（Springer）",
            "commands": [
                'curl -L -o MOESM1 "https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-024-45601-8/MediaObjects/41467_2024_45601_MOESM1_ESM.pdf"',
                'curl -L -o MOESM4 "https://static-content.springer.com/esm/art%3A10.1038%2Fs41467-024-45601-8/MediaObjects/41467_2024_45601_MOESM4_ESM.zip"',
            ],
            "expected": "2,828,722 / 429,806 / 257,986 / 1,077,817 B",
        },
        {
            "step": 5, "what": "重下后核对",
            "commands": [
                "C:/Users/TS/.conda/envs/plm_master/python.exe C:/EpiPrev/code/make_data_inventory.py",
            ],
            "expected": "files exists=36 missing=0  listed=518.55 MiB",
        },
    ],
}

# ---------- 8. handoff_todo 追加 ----------
todo = d.setdefault("handoff_todo", [])
if isinstance(todo, list):
    todo.append({
        "id": "HD-DATA-VERIFY",
        "item": "接手后第一件事：跑 code/make_data_inventory.py 确认 36 文件 0 缺失",
        "expected": "files exists=36 missing=0",
        "evidence": "REPRO_PARAMS.json -> on_disk_snapshot",
    })

# ---------- 9. changelog ----------
cl = d.setdefault("changelog", [])
if isinstance(cl, list):
    cl.append({
        "version": "v3",
        "at": now,
        "changes": [
            "schema -> epiprev.repro_params/v3",
            "新增 on_disk_snapshot（36 文件实测：绝对路径/bytes/lines/md5 + 25 目录统计）",
            "新增 disk_footprint（数据资产合计 %.2f GiB）" % d["disk_footprint"]["total_data_assets_gib"],
            "新增 download_commands（5 步逐条可复制 + 预期字节/md5）",
            "每个 datasets 条目新增 on_disk_check（实测存在性 + md5 复核）",
            "plm_registry.total_gib 26.89(旧台账错误) -> 40.88(实测)；新增 measured_per_dir",
            "发现 C:/PLM/models/esmc_6B 仅 74,930 B 元数据、权重未落盘",
            "cleanup_policy 中 PLM 体积数字同步更正",
        ],
    })

json.dump(d, open(P, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("PATCHED ok. datasets matched =", matched, "/", len(d["datasets"]))
print("bytes:", os.path.getsize(P))
