# -*- coding: utf-8 -*-
"""Rebuild body_fixed.tex: start from clean body.tex, add citations properly."""
import re

with open(r"C:\EpiPrev\manuscript\final_paper\body.tex", "r", encoding="utf-8") as f:
    body = f.read()

# Count what we have
cites = re.findall(r"\\cite[p]?\{([^}]+)\}", body)
print(f"Cites in body.tex: {len(cites)}")
unique = set()
for c in cites:
    for k in c.split(","):
        unique.add(k.strip())
print(f"Unique keys: {len(unique)}")
refs = re.findall(r"\\ref\{(.*?)\}", body)
print(f"Ref hyperlinks: {len(refs)}")
words = body.split()
print(f"Word count: {len(words)}")

# Count per section
sections = ["Introduction", "Results", "Discussion", "Materials and methods", "Conclusion"]
for sec in sections:
    pattern = rf"\\section\{{{sec}\}}(.*?)(?=\\section|\Z)"
    m = re.search(pattern, body, re.DOTALL)
    if m:
        text = m.group(1)
        # Also grab subsections within this section
        subsection_pattern = rf"\\subsection\{{(.*?)\}}(.*?)(?=\\subsection|\\section|\Z)"
        subsections = re.findall(subsection_pattern, text)
        total_cites = len(re.findall(r"\\cite", text))
        total_words = len(text.split())
        print(f"  {sec}: {total_cites} cites, {total_words} words")
        for sub, subtext in subsections:
            sub_cites = len(re.findall(r"\\cite", subtext))
            sub_words = len(subtext.split())
            print(f"    - {sub}: {sub_cites} cites, {sub_words} words")
