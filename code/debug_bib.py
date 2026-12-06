# -*- coding: utf-8 -*-
import re

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()

print(f'File size: {len(bib)} bytes', flush=True)
print(f'Has J2015114: {"J2015114" in bib}', flush=True)

entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)
print(f'Parsed entries: {len(entries)}', flush=True)

# Find specific entries
for ent_type, key, body in entries:
    if key == 'J2015114':
        ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
        am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
        if ym and am:
            print(f'J2015114: year={ym.group(1)}, author={am.group(1)[:80]}', flush=True)
    if key == 'Larman2011130':
        ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
        am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
        if ym and am:
            print(f'Larman2011130: year={ym.group(1)}, author={am.group(1)[:80]}', flush=True)
    if key == 'CliffordJoakim202219':
        ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
        am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
        if ym and am:
            print(f'CliffordJoakim202219: year={ym.group(1)}, author={am.group(1)[:80]}', flush=True)

# Build mapping
author_year_key = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym and am:
        year = ym.group(1)
        author = am.group(1).split(' and ')[0].strip()
        author_clean = re.sub(r'\\[a-zA-Z]+', '', author)  # strip LaTeX accent commands
        author_clean = re.sub(r'[^a-zA-Z]', '', author_clean).lower()
        author_year_key[(author_clean, year)] = key

print(f'Total mappings: {len(author_year_key)}', flush=True)
print(f'xu,2015 -> {author_year_key.get(("xu","2015"), "NOT FOUND")}', flush=True)
print(f'larman,2011 -> {author_year_key.get(("larman","2011"), "NOT FOUND")}', flush=True)
print(f'clifford,2022 -> {author_year_key.get(("clifford","2022"), "NOT FOUND")}', flush=True)
