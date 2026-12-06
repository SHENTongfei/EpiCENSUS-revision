# -*- coding: utf-8 -*-
"""Compare body.tex (clean) vs body_fixed.tex (corrupted)."""
import re

with open(r"C:\EpiPrev\manuscript\final_paper\body.tex", "r", encoding="utf-8") as f:
    body = f.read()
with open(r"C:\EpiPrev\manuscript\final_paper\body_fixed.tex", "r", encoding="utf-8") as f:
    fixed = f.read()

print(f"body.tex size: {len(body)}")
print(f"body_fixed.tex size: {len(fixed)}")

# Find Discussion in both
m1 = re.search(r"\\section\{Discussion\}(.*?)(?=\\section|$)", body, re.DOTALL)
m2 = re.search(r"\\section\{Discussion\}(.*?)(?=\\section|$)", fixed, re.DOTALL)
if m1 and m2:
    print(f"Discussion body.tex: {len(m1.group(1))} chars")
    print(f"Discussion body_fixed.tex: {len(m2.group(1))} chars")
    if m1.group(1) == m2.group(1):
        print("Discussion sections are IDENTICAL")
    else:
        print("Discussion sections DIFFER")
        for i, (a, b) in enumerate(zip(m1.group(1), m2.group(1))):
            if a != b:
                print(f"First diff at char {i}")
                print(f"  body:    ...{a[max(0,i-30):i+30]}...")
                print(f"  fixed:   ...{b[max(0,i-30):i+30]}...")
                break

# Count cites per section in body.tex
sections = ["Introduction", "Results", "Discussion", "Materials and methods", "Conclusion"]
for sec in sections:
    pattern = rf"\\section\{{{sec}\}}(.*?)(?=\\section)"
    m = re.search(pattern, body, re.DOTALL)
    if m:
        text = m.group(1)
        cites = len(re.findall(r"\\cite", text))
        words = len(text.split())
        print(f"{sec}: {cites} cites, {words} words")
    else:
        print(f"{sec}: NOT FOUND")
