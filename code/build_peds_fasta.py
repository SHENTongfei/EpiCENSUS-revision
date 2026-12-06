# -*- coding: utf-8 -*-
"""build_peds_fasta.py — REBUILD_SPEC §1 关键产物一：peds_15mer fasta
源: Dolphyn repo trainingdata/peds_features_15mer.csv + peds_labels_15mer.csv
    (3,456 行, index=行 ID, 末段 = GGGGS 开头 20-aa)
产出: 剥 GGGGS linker 取 15-aa →
    data/processed/peds_15mer_all.fasta   (3,456 行全量)
    data/processed/peds_15mer_unique.fasta (>uniq_{k}_{peptide} n_rows={m}, 契约对齐 extract 脚本)
    data/processed/row2peptide.tsv        (row_id -> peptide)
    data/processed/fasta_stats.json       (双断言证据: 3456 行 / 3433 unique / 零非标准氨基酸)
"""
import os, json, hashlib, time

SRC_FEAT = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata/peds_features_15mer.csv"
SRC_LAB = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata/peds_labels_15mer.csv"
OUT_DIR = r"C:/EpiPrev/data/processed"
LOG = r"C:/EpiPrev/logs/build_fasta.txt"

EXPECT_ROWS = 3456
EXPECT_UNIQUE = 3433
STANDARD_AA = set("ACDEFGHIKLMNPQRSTVWY")


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    print(msg)


def sha_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    log("build_peds_fasta start")

    with open(SRC_FEAT, encoding="utf-8") as f:
        feat_lines = f.read().splitlines()
    with open(SRC_LAB, encoding="utf-8") as f:
        lab_lines = f.read().splitlines()

    # 对拍两个表的行 ID
    feat_ids = [ln.split(",", 1)[0] for ln in feat_lines[1:] if ln.strip()]
    lab_ids = [ln.split(",", 1)[0] for ln in lab_lines[1:] if ln.strip()]
    assert len(feat_ids) == EXPECT_ROWS, f"features rows {len(feat_ids)} != {EXPECT_ROWS}"
    assert len(lab_ids) == EXPECT_ROWS, f"labels rows {len(lab_ids)} != {EXPECT_ROWS}"
    assert feat_ids == lab_ids, "features/labels row-id misalignment"
    log(f"rows {len(feat_ids)} == {EXPECT_ROWS}, features/labels aligned")

    rows = []
    bad_parse = []
    for rid in feat_ids:
        parts = rid.split("_")
        last = parts[-1]
        # 末段 = 20-aa 且以 GGGGS 开头 -> 剥 linker; 否则按 15-mer 原样
        if len(last) == 20 and last.startswith("GGGGS") and set(last) <= STANDARD_AA:
            pep = last[5:]
        elif len(last) == 15 and set(last) <= STANDARD_AA:
            pep = last
        else:
            bad_parse.append(rid)
            continue
        assert len(pep) == 15, f"peptide len != 15: {rid} -> {pep}"
        rows.append((rid, pep))

    assert not bad_parse, f"unparsed rows ({len(bad_parse)}): {bad_parse[:5]}"
    assert len(rows) == EXPECT_ROWS, f"parsed rows {len(rows)} != {EXPECT_ROWS}"

    peps = [p for _, p in rows]
    uniq = sorted(set(peps))
    log(f"parsed 3456/3456, unique {len(uniq)} (expect {EXPECT_UNIQUE})")
    assert len(uniq) == EXPECT_UNIQUE, f"unique {len(uniq)} != {EXPECT_UNIQUE}"

    # 零非标准氨基酸断言
    bad_aa = sorted({c for p in peps for c in p if c not in STANDARD_AA})
    assert not bad_aa, f"non-standard AA present: {bad_aa}"
    log("zero non-standard AA: PASS")

    # 全量 fasta
    p_all = os.path.join(OUT_DIR, "peds_15mer_all.fasta")
    with open(p_all, "w", encoding="utf-8") as f:
        for rid, pep in rows:
            f.write(f">{rid}\n{pep}\n")

    # unique fasta（契约: >uniq_{k}_{peptide} n_rows={m}）
    pep2rows = {}
    for rid, pep in rows:
        pep2rows.setdefault(pep, []).append(rid)
    p_uniq = os.path.join(OUT_DIR, "peds_15mer_unique.fasta")
    with open(p_uniq, "w", encoding="utf-8") as f:
        for k, pep in enumerate(uniq):
            f.write(f">uniq_{k}_{pep} n_rows={len(pep2rows[pep])}\n{pep}\n")

    # row2peptide.tsv
    p_map = os.path.join(OUT_DIR, "row2peptide.tsv")
    with open(p_map, "w", encoding="utf-8") as f:
        f.write("row_id\tpeptide\n")
        for rid, pep in rows:
            f.write(f"{rid}\t{pep}\n")

    max_rows = max(len(v) for v in pep2rows.values())
    stats = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "source_features": SRC_FEAT,
        "source_labels": SRC_LAB,
        "source_features_sha256": sha_file(SRC_FEAT),
        "source_labels_sha256": sha_file(SRC_LAB),
        "rows": len(rows),
        "unique_peptides": len(uniq),
        "max_rows_per_peptide": max_rows,
        "non_standard_aa": [],
        "asserts": {"rows_3456": True, "unique_3433": True, "zero_nonstd_aa": True},
        "artifacts": {"all_fasta": p_all, "unique_fasta": p_uniq, "row2peptide": p_map},
        "all_fasta_sha256": sha_file(p_all),
        "unique_fasta_sha256": sha_file(p_uniq),
    }
    p_stats = os.path.join(OUT_DIR, "fasta_stats.json")
    with open(p_stats, "w", encoding="utf-8") as f:
        json.dump(stats, f, ensure_ascii=False, indent=2)

    log(f"DONE all={p_all} unique={p_uniq} max_rows_per_peptide={max_rows}")
    log("build_peds_fasta PASS")


if __name__ == "__main__":
    main()
