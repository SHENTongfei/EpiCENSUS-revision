# -*- coding: utf-8 -*-
"""Quick check of body_fixed.tex content."""
with open(r"C:\EpiPrev\manuscript\final_paper\body_fixed.tex", "r", encoding="utf-8") as f:
    c = f.read()

print(f"File length: {len(c)}")
print(f"Has \\\\citep: {c.count(chr(92)+'\\citep') > 0}")
print(f"Has \\cite: {c.count(chr(92)+'cite') > 0}")

import re
# Find lines with citations
lines = c.split('\n')
for i, line in enumerate(lines):
    if 'et al.' in line or 'et al,' in line:
        print(f"Line {i}: {line[:120]}")
        if i > 200:
            break

# Find Discussion
idx = c.find(r"\section{Discussion}")
if idx >= 0:
    print(f"\nDiscussion starts at char {idx}")
    print(repr(c[idx:idx+300]))

# Count refs
refs = re.findall(r'\\ref\{(.*?)\}', c)
print(f"\nRef count: {len(refs)}")
print(f"Sample refs: {refs[:10]}")

# Check for author-year patterns
ay = re.findall(r'\([A-Z][a-z]+ et al\., \d{4}\)', c)
print(f"Author-year patterns: {len(ay)}")
if ay:
    print(f"Sample: {ay[:5]}")
