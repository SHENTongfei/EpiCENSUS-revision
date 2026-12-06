#!/usr/bin/env python
"""Generate docs/checksums_repo.txt and docs/10_data_manifest.md.

Run from the repository root:
    python scripts/make_manifest.py
"""
import hashlib
import os
from collections import defaultdict

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SKIP_DIRS = {".git", "__pycache__", ".assets_tmp", ".venv", "venv"}
CHECKSUM_OUT = os.path.join(ROOT, "docs", "checksums_repo.txt")
MANIFEST_OUT = os.path.join(ROOT, "docs", "10_data_manifest.md")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return f"{n:.1f}{unit}"
        n /= 1024
    return f"{n:.1f}TB"


def main():
    rows = []
    by_top = defaultdict(lambda: [0, 0])  # size, count
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = [d for d in dn if d not in SKIP_DIRS]
        for name in fn:
            path = os.path.join(dp, name)
            rel = os.path.relpath(path, ROOT).replace("\\", "/")
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            rows.append((rel, size))
            top = rel.split("/")[0] if "/" in rel else "(root)"
            by_top[top][0] += size
            by_top[top][1] += 1

    rows.sort()
    os.makedirs(os.path.dirname(CHECKSUM_OUT), exist_ok=True)
    with open(CHECKSUM_OUT, "w", encoding="utf-8") as fh:
        fh.write("# sha256  relative/path\n")
        for rel, size in rows:
            if size > 95 * 1024 * 1024:
                continue
            fh.write(f"{sha256(os.path.join(ROOT, rel))}  {rel}\n")

    lines = []
    lines.append("# 数据与产物清单（自动生成）\n")
    lines.append("> 由 `scripts/make_manifest.py` 生成，请勿手改。\n")
    total = sum(s for _, s in rows)
    lines.append(f"仓库文件数：**{len(rows)}**；总体积：**{human(total)}**。\n")
    lines.append("## 按顶层目录\n")
    lines.append("| 目录 | 文件数 | 体积 |")
    lines.append("|---|---:|---:|")
    for top, (size, count) in sorted(by_top.items(), key=lambda x: -x[1][0]):
        lines.append(f"| `{top}/` | {count} | {human(size)} |")

    lines.append("\n## 主要数据文件\n")
    lines.append("| 路径 | 大小 |")
    lines.append("|---|---:|")
    for rel, size in rows:
        if rel.startswith("data/") and (size > 512 * 1024 or rel.endswith((".npz", ".fasta", ".csv"))):
            lines.append(f"| `{rel}` | {human(size)} |")

    lines.append("\n## GitHub Releases 大文件\n")
    lines.append("| 资产 | 内容 | 体积 |")
    lines.append("|---|---|---:|")
    release = [
        ("embeddings-peds.tar", "PEDS 各塔/多长度嵌入 + concat + assembled", "~800 MB"),
        ("embeddings-vrc2.tar", "VRC2 六塔嵌入", "~190 MB"),
        ("embeddings-myimm.tar", "MyImm 六塔嵌入", "~660 MB"),
        ("embeddings-vrc.tar", "VRC 六塔嵌入", "~335 MB"),
        ("embeddings-hfc.tar.part-00/01", "HFC 九塔嵌入（2 卷，cat 后解包）", "~2.6 GB"),
        ("embeddings-extra.tar", "row_embeddings / more_tower / external", "~1.1 GB"),
        ("interp-shap.tar", "SHAP 归因数组（3 个 npz）", "~527 MB"),
        ("raw-large.tar", ">95 MB 的原始文件（OSF 102 MB 等）", "~160 MB"),
        ("baselines-repo.tar", "BepiPred-3.0 / EpiDope / mhf 参考实现", "~460 MB"),
        ("bp3-residue.tar.part-00…", "BepiPred-3.0 残基级缓存（分卷）", "~8.1 GB"),
    ]
    for a, b, c in release:
        lines.append(f"| `{a}` | {b} | {c} |")

    lines.append("\n## 校验\n")
    lines.append("```bash")
    lines.append("python scripts/verify_checksums.py --manifest docs/checksums_repo.txt")
    lines.append("python scripts/verify_checksums.py --manifest docs/checksums_release.txt --optional")
    lines.append("```")

    with open(MANIFEST_OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(f"wrote {CHECKSUM_OUT} ({len(rows)} files)")
    print(f"wrote {MANIFEST_OUT}")


if __name__ == "__main__":
    main()
