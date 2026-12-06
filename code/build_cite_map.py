# -*- coding: utf-8 -*-
"""Build citation mapping from author-year to \citep{key} from references.bib."""
import re

with open(r"C:\EpiPrev\manuscript\refs\references.bib", "r", encoding="utf-8") as f:
    bib = f.read()

# Split into entries by @ symbol
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)
print(f"Total entries parsed: {len(entries)}")

# Build year->list of keys
year_to_keys = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    if ym:
        year = ym.group(1)
        year_to_keys.setdefault(year, []).append(key)

# Show all years
for y in sorted(year_to_keys.keys()):
    print(f"  {y}: {year_to_keys[y]}")
