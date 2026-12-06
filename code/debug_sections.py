# -*- coding: utf-8 -*-
import re

with open(r"C:\EpiPrev\manuscript\final_paper\body_fixed.tex", "r", encoding="utf-8") as f:
    c = f.read()

print(f"Total length: {len(c)}")

# Find all section headers
for m in re.finditer(r"\\section\{(.*?)\}", c):
    print(f"  Section at {m.start()}: {m.group(1)}")

# Check for Discussion
idx = c.find(r"\section{Discussion}")
print(f"\nDiscussion found at: {idx}")
if idx >= 0:
    print(repr(c[idx:idx+100]))

# Check for Materials and methods
idx2 = c.find(r"\section{Materials and methods}")
print(f"\nMaterials found at: {idx2}")
if idx2 >= 0:
    print(repr(c[idx2:idx2+100]))

# Count \citep occurrences
cite_count = c.count(r"\citep")
print(f"\nTotal \\citep occurrences: {cite_count}")

# Check Discussion section content
if idx >= 0 and idx2 >= 0:
    disc = c[idx:idx2]
    disc_cites = disc.count(r"\citep")
    print(f"Discussion section: {len(disc)} chars, {disc_cites} cites")
