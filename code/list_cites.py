# -*- coding: utf-8 -*-
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)

last_to_key = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym and am:
        year = ym.group(1)
        author_raw = am.group(1).split(' and ')[0].strip()
        if ',' in author_raw:
            last_name = author_raw.split(',')[0].strip()
        else:
            parts = author_raw.split()
            last_name = parts[-1] if parts else author_raw
        last_name_clean = re.sub(r'[^a-zA-Z]', '', last_name).lower()
        last_to_key[(last_name_clean, year)] = key

with open(r'C:\EpiPrev\code\available_cites.txt', 'w', encoding='utf-8') as f:
    for (last, year), key in sorted(last_to_key.items()):
        f.write(f'{last},{year} -> {key}\n')

print(f'Total mappings: {len(last_to_key)}', file=sys.stderr)
# Show available years
years = set(y for _, y in last_to_key)
print(f'Years: {sorted(years)}', file=sys.stderr)
