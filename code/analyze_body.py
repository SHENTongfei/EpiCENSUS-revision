# -*- coding: utf-8 -*-
"""Analyze body_fixed.tex for corruption and stats."""
import re

with open(r"C:\EpiPrev\manuscript\final_paper\body_fixed.tex", "r", encoding="utf-8") as f:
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
sections = re.findall(r"\\section\{(.*?)\}", content)
print("Sections:")
for s in sections:
    print(f"  - {s}")

# Check Discussion section for corruption
match = re.search(r"\\section\{Discussion\}(.*?)(?=\\section|$)", content, re.DOTALL)
if match:
    discussion = match.group(1)
    # Count citation density per paragraph
    paragraphs = [p.strip() for p in discussion.split("\n\n") if p.strip()]
    print(f"\nDiscussion paragraphs: {len(paragraphs)}")
    for i, p in enumerate(paragraphs[:5]):
        cite_count = len(re.findall(r"\\cite", p))
        print(f"  Para {i}: {cite_count} cites, {len(p)} chars")
        # Check for obvious corruption signs
        if "\\cite{" in p and p.count("\\cite{") > 5:
            print(f"    *** HIGH CITATION DENSITY ***")
