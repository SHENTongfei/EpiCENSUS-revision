# -*- coding: utf-8 -*-
"""Analyze main.tex for stats and issues."""
import re

with open(r"C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\main.tex", "r", encoding="utf-8") as f:
    content = f.read()

cites = re.findall(r"\\cite[p]?\{([^}]+)\}", content)
print(f"Total cite calls: {len(cites)}")
unique = set()
for c in cites:
    for k in c.split(","):
        unique.add(k.strip())
print(f"Unique keys: {len(unique)}")
refs = re.findall(r"\\ref\{(.*?)\}", content)
print(f"Ref hyperlinks: {len(refs)}")
words = content.split()
print(f"Word count: {len(words)}")
abs_count = content.count(r"\begin{abstract}")
print(f"Abstract blocks: {abs_count}")
sections = re.findall(r"\\section\{(.*?)\}", content)
print("Sections:")
for s in sections:
    print(f"  - {s}")

# Find duplicate abstract
abstract_starts = [m.start() for m in re.finditer(r"\\begin\{abstract\}", content)]
print(f"\nAbstract start positions: {abstract_starts}")
