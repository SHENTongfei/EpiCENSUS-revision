# -*- coding: utf-8 -*-
"""Convert remaining author-year citations in body_fixed.tex to \citep{}."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'

with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)

last_to_key = {}
full_to_key = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym and am:
        year = ym.group(1)
        author_raw = am.group(1).split(' and ')[0].strip()
        author_stripped = re.sub(r'\\[a-zA-Z]+', '', author_raw)
        author_clean = re.sub(r'[^a-zA-Z]', '', author_stripped).lower()
        full_to_key[(author_clean, year)] = key
        if ',' in author_raw:
            last_name = author_raw.split(',')[0].strip()
        else:
            parts = author_raw.split()
            last_name = parts[-1] if parts else author_raw
        last_name_clean = re.sub(r'[^a-zA-Z]', '', last_name).lower()
        last_to_key[(last_name_clean, year)] = key

def resolve(last, year):
    return last_to_key.get((last, year)) or full_to_key.get((last, year))

with open(path, 'r', encoding='utf-8') as f:
    body = f.read()

# Convert remaining author-year citations in parens
# Pattern: (Author et al., YEAR) or (Author and Author, YEAR) or (Author, YEAR)
# Also handle multi-citation: (Author1, YEAR; Author2 et al., YEAR)
def convert_remaining(match):
    inner = match.group(1)
    # Skip if already has \citep
    if r'\citep' in inner:
        return match.group(0)
    parts = [p.strip() for p in inner.split(';')]
    keys = []
    all_ok = True
    for part in parts:
        # Remove trailing period if any
        part = part.rstrip('.')
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+)\s+et al\.,\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            k = resolve(last, m.group(2))
            if k: keys.append(k)
            else: all_ok = False; continue
            continue
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+)\s+and\s+([A-Za-z][a-zA-Z\'\-]+),\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            k = resolve(last, m.group(3))
            if k: keys.append(k)
            else: all_ok = False; continue
            continue
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+),\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            k = resolve(last, m.group(2))
            if k: keys.append(k)
            else: all_ok = False; continue
    if all_ok and keys:
        return r'\citep{' + ','.join(keys) + '}'
    return match.group(0)

# Match parenthetical citations with years
new_body = re.sub(
    r'\(([^)]+(?:et al\.|and\s+[A-Z][a-zA-Z][a-zA-Z\s]*?)[^)]*\d{4}[^)]*)\)',
    convert_remaining,
    body
)

# Also handle single-author: (Author, YEAR)
new_body = re.sub(
    r'\(([^)]+(?:,\s*\d{4})[^)]*)\)',
    convert_remaining,
    new_body
)

cite_count = len(re.findall(r'\\citep\{[^}]+\}', new_body))
ref_count = len(re.findall(r'\\ref\{[^}]+\}', new_body))
print(f'After conversion: citep={cite_count}, ref={ref_count}', file=sys.stderr)

# Check remaining unconverted
unc = re.findall(r'\([A-Z][a-zA-Z][a-zA-Z\s\.]+,\s*\d{4}\)', new_body)
unc = [u for u in set(unc) if r'\citep' not in u]
if unc:
    print(f'Remaining unconverted ({len(unc)}):', file=sys.stderr)
    for u in unc[:10]:
        print(f'  {u!r}', file=sys.stderr)

with open(path, 'w', encoding='utf-8') as f:
    f.write(new_body)

# Per-section
sections = re.split(r'(?=\\section\{)', new_body)
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        nw = len(s.split())
        print(f'  {name}: citep={nc}, ref={nr}, words={nw}', file=sys.stderr)

print('Done', file=sys.stderr)
