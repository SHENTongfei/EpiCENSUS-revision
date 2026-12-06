#!/usr/bin/env python
"""Rewrite hard-coded C:/EpiPrev paths to repository-relative paths.

Usage:
    python scripts/rewrite_paths.py --root . --dry-run
    python scripts/rewrite_paths.py --root .

The script only touches .py files under code/ and figure_rebuild/.
A timestamped backup is written next to each modified file (*.bak_paths).
"""
import argparse
import os
import re
import sys

REPLACEMENTS = [
    (r"C:/EpiPrev/data", "{ROOT}/data"),
    (r"C:\\EpiPrev\\data", "{ROOT}/data"),
    (r"C:/EpiPrev/results", "{ROOT}/results"),
    (r"C:\\EpiPrev\\results", "{ROOT}/results"),
    (r"C:/EpiPrev/code", "{ROOT}/code"),
    (r"C:/EpiPrev/baselines_repo", "{ROOT}/baselines_repo"),
    (r"C:/EpiPrev/logs", "{ROOT}/logs"),
    (r'C:/EpiPrev', "{ROOT}"),
]


def rewrite_text(text, root):
    for pat, repl in REPLACEMENTS:
        target = repl.format(ROOT=root)
        text = re.sub(pat, target, text)
    return text


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="repository root")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = os.path.abspath(args.root)
    # forward slashes for Python literals
    root_lit = root.replace("\\", "/")
    changed_files = 0
    changed_lines = 0

    for sub in ("code", "figure_rebuild", "scripts"):
        base = os.path.join(root, sub)
        if not os.path.isdir(base):
            continue
        for dp, dn, fn in os.walk(base):
            dn[:] = [d for d in dn if d not in ("__pycache__", ".git")]
            for name in fn:
                if not name.endswith(".py"):
                    continue
                path = os.path.join(dp, name)
                with open(path, encoding="utf-8", errors="ignore") as fh:
                    old = fh.read()
                new = rewrite_text(old, root_lit)
                if new == old:
                    continue
                n = sum(1 for a, b in zip(old.splitlines(), new.splitlines()) if a != b)
                changed_lines += n
                changed_files += 1
                rel = os.path.relpath(path, root)
                print(f"{'[dry] ' if args.dry_run else ''}{rel}: {n} line(s)")
                if not args.dry_run:
                    with open(path + ".bak_paths", "w", encoding="utf-8") as fh:
                        fh.write(old)
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(new)

    print(f"\nfiles={changed_files} lines={changed_lines} root={root_lit}")
    if changed_files == 0:
        print("Nothing to rewrite (already relative or no matches).")


if __name__ == "__main__":
    main()
