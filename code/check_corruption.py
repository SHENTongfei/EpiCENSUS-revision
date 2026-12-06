# -*- coding: utf-8 -*-
"""Rebuild body_fixed.tex from body.tex + fix Discussion corruption."""
import re

with open(r"C:\EpiPrev\manuscript\final_paper\body.tex", "r", encoding="utf-8") as f:
    body = f.read()

# The clean body.tex has the Discussion in proper form.
# We need to identify which version is clean by checking for corruption signs.
# Corruption signs: repeated citation blocks mid-sentence, incomplete sentences, Chinese chars

# Check for obvious corruption in body_fixed.tex
with open(r"C:\EpiPrev\manuscript\final_paper\body_fixed.tex", "r", encoding="utf-8") as f:
    fixed = f.read()

# Look for Chinese characters (clear corruption sign)
chinese_in_fixed = bool(re.search(r"[\u4e00-\u9fff]", fixed))
chinese_in_body = bool(re.search(r"[\u4e00-\u9fff]", body))
print(f"Chinese chars in body_fixed: {chinese_in_fixed}")
print(f"Chinese chars in body: {chinese_in_body}")

# Count duplicate cite blocks in each
for name, content in [("body_fixed", fixed), ("body", body)]:
    # Find Discussion
    m = re.search(r"\\section\{Discussion\}(.*?)(?=\\section|\Z)", content, re.DOTALL)
    if m:
        disc = m.group(1)
        # Count paragraphs with >5 cites
        paras = [p.strip() for p in disc.split("\n\n") if p.strip()]
        heavy = sum(1 for p in paras if p.count("\\cite{") > 5)
        print(f"{name} Discussion: {len(paras)} paras, {heavy} with >5 cites")
        # Check for broken sentence patterns
        broken = re.findall(r".{0,50}\\cite\{[^}]+\}.*?\\cite\{[^}]+\}.{0,50}", disc)
        print(f"  {name}: {len(broken)} potential citation-doubling patterns")
