# -*- coding: utf-8 -*-
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
body_path = r'C:\EpiPrev\manuscript\final_paper\body.tex'
out_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'

with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)
print(f'Parsed {len(entries)} bib entries')

# Build mappings
year_to_keys = {}
author_year_key = {}  # (first_author_lower, year) -> key
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym:
        year = ym.group(1)
        year_to_keys.setdefault(year, []).append(key)
    if ym and am:
        year = ym.group(1)
        author = am.group(1).split(' and ')[0].strip()
        author_n = re.sub(r'\s+', '', author).lower()
        author_year_key[(author_n, year)] = key

print(f'Years: {sorted(year_to_keys.keys())}')
print(f'Author-year mappings: {len(author_year_key)}')

# Also build reverse: key -> (author, year)
key_to_ay = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym and am:
        year = ym.group(1)
        author = am.group(1).split(' and ')[0].strip()
        key_to_ay[key] = (author, year)

print(f'Key->(author,year): {len(key_to_ay)}')

with open(body_path, 'r', encoding='utf-8') as f:
    body = f.read()

# Convert (Author et al., YEAR) -> \citep{KEY}
# Pattern: (LastName et al., YEAR) or (LastName and LastName, YEAR)
def convert_citation(match):
    text = match.group(0)
    inner = match.group(1)
    # Extract last author and year
    # Patterns: "Author et al., YEAR" or "Author and Author, YEAR"
    m = re.match(r'([A-Z][a-z]+)\s+(?:et al\.|and\s+[A-Z][a-z]+),?\s*(\d{4})\)?$', inner.strip())
    if m:
        author = m.group(1).lower()
        year = m.group(2)
        key = author_year_key.get((author, year))
        if key:
            return r'\citep{' + key + '}'
    # Try single author (no "et al.")
    m2 = re.match(r'([A-Z][a-z]+),?\s*(\d{4})\)?$', inner.strip())
    if m2:
        author = m2.group(1).lower()
        year = m2.group(2)
        key = author_year_key.get((author, year))
        if key:
            return r'\citep{' + key + '}'
    return text  # leave as-is if no mapping

# Match patterns like (Author et al., 2015) or (Author and Author, 2020)
pattern = r'\(([^)]+?\s+(?:et al\.|and\s+[A-Z][a-z]+)\s*,\s*\d{4})\)'
body_fixed = re.sub(pattern, convert_citation, body)

# Also handle single-author citations like (Kapoor and Narayanan, 2023)
pattern2 = r'\(([^)]+?\s+and\s+[A-Z][a-z]+\s*,\s*\d{4})\)'
body_fixed = re.sub(pattern2, convert_citation, body_fixed)

# Handle multi-citation: (Author1 et al., 2015; Author2 et al., 2016)
def convert_multi_citation(match):
    inner = match.group(1)
    parts = inner.split(';')
    converted = []
    for part in parts:
        part = part.strip()
        m = re.match(r'([A-Z][a-z]+)\s+(?:et al\.|and\s+[A-Z][a-z]+),?\s*(\d{4})', part)
        if m:
            author = m.group(1).lower()
            year = m.group(2)
            key = author_year_key.get((author, year))
            if key:
                converted.append(key)
    if converted:
        return r'\citep{' + ','.join(converted) + '}'
    return match.group(0)

pattern_multi = r'\(([^)]+?(?:et al\.|and\s+[A-Z][a-z]+)\s*,\s*\d{4}(?:\s*;\s*[A-Z][a-z]+\s+(?:et al\.|and\s+[A-Z][a-z]+)\s*,\s*\d{4})+)\)'
body_fixed = re.sub(pattern_multi, convert_multi_citation, body_fixed)

print(f'After citation conversion: {body_fixed.count(r"\citep{")}')

# Convert figure/table references to \ref{}
body_fixed = re.sub(r'\bFigure\s+(\d+)\b', r'\ref{fig:fig\1}', body_fixed)
body_fixed = re.sub(r'\bFig\.\s+(\d+)\b', r'\ref{fig:fig\1}', body_fixed)
body_fixed = re.sub(r'\bTable\s+(\d+)\b', r'\ref{tab:\1}', body_fixed)
body_fixed = re.sub(r'\bTables?\s+(\d+)\b', r'\ref{tab:\1}', body_fixed)
body_fixed = re.sub(r'\bEq\.\s+(\d+)\b', r'\ref{eq:\1}', body_fixed)
body_fixed = re.sub(r'\bequation\s+(\d+)\b', r'\ref{eq:\1}', body_fixed)

print(f'After ref conversion')

# Ensure proper section headers
# Check for missing Discussion/Conclusion
if r'\section{Discussion}' not in body_fixed:
    print('WARNING: Discussion section header missing!')
if r'\section{Conclusion}' not in body_fixed:
    print('WARNING: Conclusion section header missing!')

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(body_fixed)

print(f'Written to {out_path}')
print(f'Total \\citep calls: {body_fixed.count(r"\citep{")}')
print(f'Total \\ref calls: {body_fixed.count(r"\ref{")}')
