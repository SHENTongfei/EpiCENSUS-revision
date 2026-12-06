# -*- coding: utf-8 -*-
"""
磁盘实物盘点：把每一个数据集的"现在在硬盘哪个文件夹、还在不在、多大、什么时候下的"
逐条落到 logs/data_inventory.json + logs/data_inventory.txt。

只读操作，不动任何文件。
"""
import os, json, hashlib, datetime, sys

ROOT = r"C:\EpiPrev"
RAW = os.path.join(ROOT, "data", "raw")
SRC = os.path.join(RAW, "Dolphyn-src", "Dolphyn-main")
OSF = os.path.join(RAW, "osf_6ht43")

# (标签, 绝对路径, 来源, OSF短ID或None)
TARGETS = [
    # ---- 训练集（内部主集 PEDS）----
    ("训练集·手工特征表 556维", os.path.join(SRC, r"dolphyn\trainingdata\peds_features_15mer.csv"), "GitHub kepsi/Dolphyn", None),
    ("训练集·标签表 y1",        os.path.join(SRC, r"dolphyn\trainingdata\peds_labels_15mer.csv"),   "GitHub kepsi/Dolphyn", None),
    ("训练集·序列大表 87MB",    os.path.join(RAW, "hfc_pubEpitopes.csv"),  "Zenodo 10448728", None),
    ("训练集·fasta(unique 3433)", os.path.join(ROOT, r"data\processed\peds_15mer_unique.fasta"), "本地生成(build_fasta.py)", None),
    ("训练集·fasta(all 3456)",    os.path.join(ROOT, r"data\processed\peds_15mer_all.fasta"),    "本地生成(build_fasta.py)", None),
    ("训练集·行→肽段映射",        os.path.join(ROOT, r"data\processed\row2peptide.tsv"),         "本地生成", None),
    ("训练集·fasta 统计",         os.path.join(ROOT, r"data\processed\fasta_stats.json"),        "本地生成", None),
    # ---- 外部集 E1 VRC ----
    ("外部E1·VRC 反应性标签",   os.path.join(SRC, r"data\VRC_reactivity_validation.csv"), "GitHub kepsi/Dolphyn", None),
    # ---- 外部集 E3 PhageScan ----
    ("外部E3·PhageScan logHFC",  os.path.join(SRC, r"data\PhageScan_peptide_logHFC.csv"), "GitHub kepsi/Dolphyn", None),
    ("外部E3·PhageScan 样本注解", os.path.join(SRC, r"data\PhageScan_sampleAnnotation.csv"), "GitHub kepsi/Dolphyn", None),
    ("外部E3·PhageScan 肽注解",   os.path.join(SRC, r"data\PhageScan_PeptideAnno.tsv"), "GitHub kepsi/Dolphyn", None),
    ("外部E3·PhageScan 蛋白簇",   os.path.join(SRC, r"data\PhageScan_pilot_proteinClusterReps.faa"), "GitHub kepsi/Dolphyn", None),
    # ---- 外部集 E2 PV2T ----
    ("外部E2·PV2Tannotation.csv", "osf:PV2Tannotation.csv", "OSF 6ht43", None),
    ("外部E2·PV2T_meta.tsv",      "osf:PV2T_meta.tsv",      "OSF 6ht43", None),
    ("外部E2·PV2T_meta_with_IDs.csv", "osf:PV2T_meta_with_IDs.csv", "OSF 6ht43", None),
    ("外部E2·PV2Tspecies.csv",    "osf:PV2species.csv",     "OSF 6ht43", None),
    # ---- 外部集 E4 MyImmunity ----
    ("外部E4·counts_MyImmunity", "osf:counts_annotated_MyImmunity.csv", "OSF 6ht43", None),
    ("外部E4·scores_MyImmunity", "osf:scores_MyImmunity.csv",           "OSF 6ht43", None),
    # ---- 外部集 E5 TBprog ----
    ("外部E5·counts_TBprog",  "osf:counts_annotated_TBprog.csv", "OSF 6ht43", None),
    ("外部E5·Zscores_TBprog", "osf:Zscores_TBprog.tsv",          "OSF 6ht43", None),
    # ---- 外部集 E6 SISCAPA ----
    ("外部E6·Zscores_SISCAPA",  "osf:Zscores_SISCAPA.tsv",          "OSF 6ht43", None),
    ("外部E6·counts_SISCAPA",   "osf:counts_annotated_SISCAPA.csv", "OSF 6ht43", None),
    # ---- 辅助 ----
    ("辅助·PV1_annot_tax.csv",  "osf:PV1_annot_tax.csv",  "OSF 6ht43", None),
    ("辅助·clinical_data.xlsx", "osf:clinical_data.xlsx", "OSF 6ht43", None),
    ("辅助·IEDB表位导出",       "osf:epitope_table_export_1662584662.csv", "OSF 6ht43", None),
    ("辅助·65donorZs.csv",      "osf:65donorZs.csv",      "OSF 6ht43", None),
    ("辅助·CEtable.csv",        "osf:CEtable.csv",        "OSF 6ht43", None),
    ("辅助·ce_table_lib_iedb",  "osf:ce_table_lib_iedb.csv", "OSF 6ht43", None),
    ("辅助·supplemental_table_2", "osf:supplemental_table_2.csv", "OSF 6ht43", None),
    # ---- 划分锁 ----
    ("划分锁 split_locks.json", os.path.join(ROOT, r"results\split_locks.json"), "本地生成(rebuild_split.py)", None),
    # ---- 论文补充材料 ----
    ("补充材料 MOESM1", os.path.join(RAW, r"dolphyn_suppl\41467_2024_45601_MOESM1_ESM.pdf"), "Springer s41467-024-45601-8", None),
    ("补充材料 MOESM2", os.path.join(RAW, r"dolphyn_suppl\41467_2024_45601_MOESM2_ESM.pdf"), "Springer s41467-024-45601-8", None),
    ("补充材料 MOESM3", os.path.join(RAW, r"dolphyn_suppl\41467_2024_45601_MOESM3_ESM.pdf"), "Springer s41467-024-45601-8", None),
    ("补充材料 MOESM4(SourceData)", os.path.join(RAW, r"dolphyn_suppl\41467_2024_45601_MOESM4_ESM.zip"), "Springer s41467-024-45601-8", None),
    # ---- 源码包本体 ----
    ("GitHub 源码包 zip", os.path.join(RAW, "Dolphyn-main.zip"), "GitHub codeload 直下", None),
    ("Zenodo record 元数据", os.path.join(RAW, "zenodo_10448728.json"), "Zenodo API", None),
]

DIR_TARGETS = [
    ("GitHub 源码解压目录",    os.path.join(RAW, "Dolphyn-src")),
    ("OSF 6ht43 全量目录(103文件)", OSF),
    ("Springer 补充材料目录",  os.path.join(RAW, "dolphyn_suppl")),
    ("处理后数据目录",         os.path.join(ROOT, r"data\processed")),
    ("外部集 fasta 目录(待建)", os.path.join(ROOT, r"data\external")),
    ("split 产物目录(待建)",    os.path.join(ROOT, r"data\splits")),
    ("内部嵌入输出目录(待填)",  os.path.join(ROOT, r"data\peds_15mer\embeddings")),
    ("外部集嵌入目录",         os.path.join(ROOT, r"data\embeddings_external")),
    ("PLM 权重库 C:/PLM/models", r"C:\PLM\models"),
    ("  └ esm2_3B",            r"C:\PLM\models\esm2_3B"),
    ("  └ esm2_650M",          r"C:\PLM\models\esm2_650M"),
    ("  └ esm2_650M_2",        r"C:\PLM\models\esm2_650M_2"),
    ("  └ esm3_sm",            r"C:\PLM\models\esm3_sm"),
    ("  └ esmc_6B",            r"C:\PLM\models\esmc_6B"),
    ("  └ prot_bert",          r"C:\PLM\models\prot_bert"),
    ("  └ ankh_base",          r"C:\PLM\models\ankh_base"),
    ("  └ biobert_protein",    r"C:\PLM\models\biobert_protein"),
    ("  └ prot_t5_xl",         r"C:\PLM\models\prot_t5_xl"),
    ("  └ protgpt2",           r"C:\PLM\models\protgpt2"),
    ("HF 权重缓存",            r"C:\Users\TS\.cache\huggingface\hub"),
    ("results 结果/审计目录",  os.path.join(ROOT, "results")),
    ("code 代码目录",          os.path.join(ROOT, "code")),
    ("logs 证据目录",          os.path.join(ROOT, "logs")),
    ("gpuq 调度目录",          os.path.join(ROOT, "gpuq")),
]


def md5_of(path, cap_mb=256):
    try:
        if os.path.getsize(path) > cap_mb * 1024 * 1024:
            return None
        h = hashlib.md5()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception as e:
        return "ERR:" + str(e)


def count_lines(path, cap_mb=512):
    try:
        if os.path.getsize(path) > cap_mb * 1024 * 1024:
            return None
        n = 0
        with open(path, "rb") as f:
            for _ in f:
                n += 1
        return n
    except Exception:
        return None


def dir_stats(d):
    if not os.path.isdir(d):
        return None
    n, total = 0, 0
    try:
        for r, _, fs in os.walk(d):
            for fn in fs:
                fp = os.path.join(r, fn)
                try:
                    total += os.path.getsize(fp)
                    n += 1
                except Exception:
                    pass
    except Exception as e:
        return {"error": str(e)}
    return {"files": n, "bytes": total}


def load_osf_names():
    """logs/osf_names.txt:  name | bytes | /osf_id"""
    m = {}
    p = os.path.join(ROOT, "logs", "osf_names.txt")
    if not os.path.isfile(p):
        return m
    for line in open(p, encoding="utf-8", errors="replace"):
        parts = [x.strip() for x in line.split("|")]
        if len(parts) >= 3:
            name, size, oid = parts[0], parts[1], parts[2].lstrip("/")
            m[oid] = {"name": name, "size": size}
    return m


def main():
    osf_map = load_osf_names()                       # oid -> {name,size}
    osf_by_name = {}
    for oid, meta in osf_map.items():
        osf_by_name.setdefault(meta["name"], []).append(oid)

    out = {
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "host_disk": "磁盘 0 = C 盘 NVMe YMTC PC411-1024G（健康）",
        "root": ROOT,
        "note": "只读盘点；status=EXISTS 表示文件此刻确实在这台电脑的硬盘上；MISSING 表示不在。",
        "osf_storage_note": "OSF 下载的文件以 OSF 短 ID 为文件名、无扩展名，语义名见 osf_filename 字段（映射表 logs/osf_names.txt）",
        "files": [],
        "directories": [],
        "totals": {},
    }

    for label, p, src, oid in TARGETS:
        rec = {"label": label, "expected_source": src}
        if p.startswith("osf:"):
            fname = p[4:]
            rec["osf_filename"] = fname
            cands = osf_by_name.get(fname, [])
            rec["osf_short_id"] = cands[0] if cands else None
            rec["osf_all_ids"] = cands
            rec["path"] = os.path.join(OSF, cands[0]) if cands else os.path.join(OSF, "<unknown:" + fname + ">")
        else:
            rec["path"] = p
        p2 = rec["path"]
        if os.path.isfile(p2):
            st = os.stat(p2)
            rec.update({
                "status": "EXISTS",
                "bytes": st.st_size,
                "mtime": datetime.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M:%S"),
            })
            ext = os.path.splitext(p2)[1].lower()
            if ext in (".csv", ".tsv", ".fasta", ".fa", ".faa") or rec.get("osf_filename"):
                rec["lines"] = count_lines(p2)
            if st.st_size <= 256 * 1024 * 1024:
                rec["md5"] = md5_of(p2)
        else:
            rec["status"] = "MISSING"
        out["files"].append(rec)

    for label, d in DIR_TARGETS:
        rec = {"label": label, "path": d}
        s = dir_stats(d)
        if s is None:
            rec["status"] = "MISSING"
        else:
            rec["status"] = "EXISTS"
            rec.update(s)
        out["directories"].append(rec)

    tot = sum(r.get("bytes", 0) for r in out["files"] if r["status"] == "EXISTS")
    n_ok = sum(1 for r in out["files"] if r["status"] == "EXISTS")
    n_miss = sum(1 for r in out["files"] if r["status"] == "MISSING")
    dbytes = sum(r.get("bytes", 0) for r in out["directories"] if r["status"] == "EXISTS")
    out["totals"] = {
        "files_listed": len(out["files"]),
        "files_exists": n_ok,
        "files_missing": n_miss,
        "listed_bytes": tot,
        "dirs_bytes": dbytes,
    }

    os.makedirs(os.path.join(ROOT, "logs"), exist_ok=True)
    with open(os.path.join(ROOT, "logs", "data_inventory.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    with open(os.path.join(ROOT, "logs", "data_inventory.txt"), "w", encoding="utf-8") as f:
        f.write(f"# EpiCENSUS/EpiPrev 数据实物盘点   生成时间 {out['generated_at']}\n")
        f.write(f"# {out['host_disk']}\n")
        f.write(f"# 根目录 {ROOT}\n")
        f.write(f"# 汇总: {n_ok} 个文件在盘 / {n_miss} 个缺失 / 明列数据合计 {tot:,} 字节 ({tot/2**30:.2f} GiB)\n")
        f.write("=" * 104 + "\n\n[逐文件]\n")
        for r in out["files"]:
            f.write(f"[{r['status']:7s}] {r['label']}\n")
            f.write(f"          path : {r['path']}\n")
            f.write(f"          from : {r['expected_source']}\n")
            if r.get("osf_short_id"):
                f.write(f"          osf  : {r['osf_short_id']}  ({r.get('osf_filename')})\n")
            if r["status"] == "EXISTS":
                f.write(f"          size : {r['bytes']:,} B    mtime: {r['mtime']}\n")
                if r.get("lines") is not None:
                    f.write(f"          lines: {r['lines']:,}\n")
                if r.get("md5"):
                    f.write(f"          md5  : {r['md5']}\n")
            f.write("\n")
        f.write("=" * 104 + "\n\n[逐目录]\n")
        for r in out["directories"]:
            f.write(f"[{r['status']:7s}] {r['label']}   {r['path']}\n")
            if r["status"] == "EXISTS":
                f.write(f"          files: {r['files']:,}     bytes: {r['bytes']:,} B\n")
            f.write("\n")

    print("OK ->", os.path.join(ROOT, "logs", "data_inventory.json"))
    print("files exists=%d missing=%d  listed=%.2f MiB" % (n_ok, n_miss, tot / 2**20))
    for r in out["files"]:
        if r["status"] == "MISSING":
            print("  MISSING:", r["label"], "|", r["path"])


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
