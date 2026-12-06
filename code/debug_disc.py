# -*- coding: utf-8 -*-
import re

with open(r"C:\EpiPrev\manuscript\final_paper\body_fixed.tex", "r", encoding="utf-8") as f:
    c = f.read()

# What's between Results and Materials?
idx1 = c.find(r"\section{Results}")
idx2 = c.find(r"\section{Materials and methods}")
between = c[idx1:idx2]
print(f"Between Results and Materials: {len(between)} chars")
print(f"First 500: {repr(between[:500])}")
print(f"Last 500: {repr(between[-500:])}")

# Check if there's a Discussion section at all
for s in ["Discussion", "Conclusion"]:
    idx = c.find(r"\section{" + s + r"}")
    print(f"\n\\section{{{s}}} at: {idx}")
    if idx >= 0:
        print(repr(c[idx:idx+100]))
