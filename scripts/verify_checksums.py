#!/usr/bin/env python
"""Verify SHA-256 checksums against a manifest.

Manifest format (one per line, whitespace-separated):
    <sha256>  <relative/path>

Usage:
    python scripts/verify_checksums.py --manifest docs/checksums_repo.txt
    python scripts/verify_checksums.py --manifest docs/checksums_release.txt --optional
"""
import argparse
import hashlib
import os
import sys


def sha256(path, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            b = fh.read(chunk)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--root", default=".")
    ap.add_argument("--optional", action="store_true",
                    help="do not fail on missing files")
    args = ap.parse_args()

    if not os.path.exists(args.manifest):
        print(f"manifest not found: {args.manifest}")
        return 2

    ok = bad = missing = 0
    with open(args.manifest, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(None, 1)
            if len(parts) != 2:
                continue
            expected, rel = parts
            path = os.path.join(args.root, rel)
            if not os.path.exists(path):
                missing += 1
                print(f"MISSING  {rel}")
                continue
            actual = sha256(path)
            if actual == expected:
                ok += 1
            else:
                bad += 1
                print(f"MISMATCH {rel}\n  expected {expected}\n  actual   {actual}")

    print(f"\nOK={ok}  MISMATCH={bad}  MISSING={missing}")
    if bad:
        return 1
    if missing and not args.optional:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
