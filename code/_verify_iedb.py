# -*- coding: utf-8 -*-
"""Verify IEDB export file: existence, size, md5, row/col count, header.
Path = C:/EpiPrev/data/raw/osf_6ht43/63e027dc6946a005ff7a3e2c (OSF short id).
"""
import os, hashlib

IEDB = r"C:/EpiPrev/data/raw/osf_6ht43/63e027dc6946a005ff7a3e2c"
EXPECT_MD5 = "1acc1f6185ad2f6b563a07ea8396f346"
EXPECT_BYTES = 18732536

print("exists:", os.path.exists(IEDB))
if not os.path.exists(IEDB):
    raise SystemExit("IEDB export NOT found")
sz = os.path.getsize(IEDB)
print("size_bytes:", sz, "expect", EXPECT_BYTES, "match", sz == EXPECT_BYTES)

h = hashlib.md5()
with open(IEDB, "rb") as f:
    for blk in iter(lambda: f.read(1 << 20), b""):
        h.update(blk)
print("md5:", h.hexdigest(), "expect", EXPECT_MD5, "match", h.hexdigest() == EXPECT_MD5)

# header + row count
with open(IEDB, encoding="utf-8", errors="replace") as f:
    lines = f.readlines()
header = lines[0].rstrip("\n")
print("header_cols:", len(header.split("\t")) if "\t" in header else len(header.split(",")))
print("n_lines:", len(lines))
print("header_sample:", header[:300])
print("row1_sample:", lines[1][:300] if len(lines) > 1 else "N/A")
