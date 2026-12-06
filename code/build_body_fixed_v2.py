# -*- coding: utf-8 -*-
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
body_path = r'C:\EpiPrev\manuscript\final_paper\body.tex'
out_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'

with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)
print(f'Parsed {len(entries)} bib entries', file=sys.stderr)

# Build mappings
author_year_key = {}  # (first_author_lower, year) -> key
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym and am:
        year = ym.group(1)
        author = am.group(1).split(' and ')[0].strip()
        author_n = re.sub(r'\s+', '', author).lower()
        author_year_key[(author_n, year)] = key

print(f'Author-year mappings: {len(author_year_key)}', file=sys.stderr)

with open(body_path, 'r', encoding='utf-8') as f:
    body = f.read()

# Step 1: Find all citation patterns in body for debugging
cites = re.findall(r'\([^)]+\d{4}[^)]*\)', body)
print(f'Found {len(cites)} candidate citations in body.tex', file=sys.stderr)
for c in sorted(set(cites))[:30]:
    print(f'  {c!r}', file=sys.stderr)

# Step 2: Convert citations
# Pattern A: (Author et al., YEAR) or (Author and Author, YEAR)
def convert_single(match):
    inner = match.group(1)
    # Try: Author et al., YEAR
    m = re.match(r'^([A-Z][a-zA-Z]+)\s+et al\.,\s*(\d{4})$', inner.strip())
    if m:
        author = m.group(1).lower()
        year = m.group(2)
        key = author_year_key.get((author, year))
        if key:
            return r'\citep{' + key + '}'
    # Try: Author and Author, YEAR
    m = re.match(r'^([A-Z][a-zA-Z]+)\s+and\s+([A-Z][a-zA-Z]+),\s*(\d{4})$', inner.strip())
    if m:
        author = m.group(1).lower()
        year = m.group(3)
        key = author_year_key.get((author, year))
        if key:
            return r'\citep{' + key + '}'
    # Try: Author, YEAR (single author no "et al.")
    m = re.match(r'^([A-Z][a-zA-Z]+),\s*(\d{4})$', inner.strip())
    if m:
        author = m.group(1).lower()
        year = m.group(2)
        key = author_year_key.get((author, year))
        if key:
            return r'\citep{' + key + '}'
    return match.group(0)  # leave as-is

# Match: (LastName et al., YYYY) or (LastName and LastName, YYYY)
# But NOT multi-citations with semicolons
body_fixed = re.sub(
    r'\(([^)]+(?:et al\.|and\s+[A-Z][a-zA-Z]+)[^)]*\d{4}[^)]*)\)',
    convert_single,
    body
)

# Step 3: Handle multi-citation with semicolons: (Author1 et al., 2015; Author2 et al., 2016)
def convert_multi(match):
    inner = match.group(1)
    parts = [p.strip() for p in inner.split(';')]
    keys = []
    for part in parts:
        m = re.match(r'^([A-Z][a-zA-Z]+)\s+et al\.,\s*(\d{4})$', part)
        if not m:
            m = re.match(r'^([A-Z][a-zA-Z]+)\s+and\s+([A-Z][a-zA-Z]+),\s*(\d{4})$', part)
        if not m:
            m = re.match(r'^([A-Z][a-zA-Z]+),\s*(\d{4})$', part)
        if m:
            if len(m.groups()) == 2:
                author, year = m.group(1).lower(), m.group(2)
            else:
                author, year = m.group(1).lower(), m.group(3)
            key = author_year_key.get((author, year))
            if key:
                keys.append(key)
    if keys:
        return r'\citep{' + ','.join(keys) + '}'
    return match.group(0)

# Match multi-citations containing semicolons
body_fixed = re.sub(
    r'\(([^)]+;\s*[A-Z][a-zA-Z][^)]*\d{4}[^)]*)\)',
    convert_multi,
    body_fixed
)

cite_count = body_fixed.count(r'\citep{')
print(f'After conversion: {cite_count} \\citep calls', file=sys.stderr)

# Step 4: Convert figure/table references to \ref{}
body_fixed = re.sub(r'\bFigure\s+(\d+)\b', r'\ref{fig:fig\1}', body_fixed)
body_fixed = re.sub(r'\bFig\.\s+(\d+)\b', r'\ref{fig:fig\1}', body_fixed)
body_fixed = re.sub(r'\bTable\s+(\d+)\b', r'\ref{tab:\1}', body_fixed)
body_fixed = re.sub(r'\bEq\.\s+(\d+)\b', r'\ref{eq:\1}', body_fixed)

ref_count = body_fixed.count(r'\ref{')
print(f'\\ref calls: {ref_count}', file=sys.stderr)

# Step 5: Check section headers
for sec in ['Discussion', 'Conclusion', 'Introduction', 'Results', 'Materials']:
    if rf'\section{{{sec}}}' in body_fixed:
        print(f'  Found: \\section{{{sec}}}', file=sys.stderr)
    else:
        print(f'  MISSING: \\section{{{sec}}}', file=sys.stderr)

# Step 6: Write output
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(body_fixed)

print(f'Written to {out_path}', file=sys.stderr)
