# -*- coding: utf-8 -*-
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
body_path = r'C:\EpiPrev\manuscript\final_paper\body.tex'
out_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'

with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)

# Build two mappings:
# 1. full_clean_name + year -> key
# 2. last_name_only + year -> key (for matching "Xu" -> "Xu,George J.")
full_to_key = {}   # (clean_full_name, year) -> key
last_to_key = {}   # (last_name_only, year) -> key

for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym and am:
        year = ym.group(1)
        author_raw = am.group(1).split(' and ')[0].strip()
        # Strip LaTeX accent commands like \'e -> e
        author_stripped = re.sub(r'\\[a-zA-Z]+', '', author_raw)
        # Remove non-alpha
        author_clean = re.sub(r'[^a-zA-Z]', '', author_stripped).lower()

        # Full name mapping
        full_to_key[(author_clean, year)] = key

        # Last-name-only mapping: extract last name (first word, or after comma)
        # Handle: "Xu,George J." -> last="xu"
        # Handle: "H. Benjamin Larman" -> last="larman"
        if ',' in author_raw:
            last_name = author_raw.split(',')[0].strip()
        else:
            parts = author_raw.split()
            last_name = parts[-1] if parts else author_raw
        last_name_clean = re.sub(r'[^a-zA-Z]', '', last_name).lower()
        last_to_key[(last_name_clean, year)] = key

print(f'Mappings: full={len(full_to_key)}, last={len(last_to_key)}', file=sys.stderr)
print(f'  xu,2015 -> {last_to_key.get(("xu","2015"), "MISSING")}', file=sys.stderr)
print(f'  larman,2011 -> {last_to_key.get(("larman","2011"), "MISSING")}', file=sys.stderr)
print(f'  clifford,2022 -> {last_to_key.get(("clifford","2022"), "MISSING")}', file=sys.stderr)
print(f'  kapoor,2023 -> {last_to_key.get(("kapoor","2023"), "MISSING")}', file=sys.stderr)

with open(body_path, 'r', encoding='utf-8') as f:
    body = f.read()

# Find all parenthetical citations
def find_citations(text):
    results = []
    i = 0
    while i < len(text):
        if text[i] == '(':
            depth = 1
            j = i + 1
            while j < len(text) and depth > 0:
                if text[j] == '(':
                    depth += 1
                elif text[j] == ')':
                    depth -= 1
                j += 1
            if depth == 0:
                inner = text[i+1:j-1]
                if re.search(r'\d{4}', inner):
                    results.append((i, j-1, inner))
                i = j
            else:
                i += 1
        else:
            i += 1
    return results

cites = find_citations(body)
print(f'Found {len(cites)} citation spans', file=sys.stderr)

def extract_authors_year(inner):
    """Extract (last_name_clean, year) pairs from a citation string."""
    pairs = []
    parts = [p.strip() for p in inner.split(';')]
    for part in parts:
        # "Author et al., YEAR"
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+)\s+et al\.,\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            pairs.append((last, m.group(2)))
            continue
        # "Author and Author, YEAR"
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+)\s+and\s+([A-Za-z][a-zA-Z\'\-]+),\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            pairs.append((last, m.group(3)))
            continue
        # "Author, YEAR" (single)
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+),\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            pairs.append((last, m.group(2)))
            continue
    return pairs

replacement_map = {}
converted_count = 0
failed_keys = []

for start, end, inner in cites:
    pairs = extract_authors_year(inner)
    if pairs:
        keys = []
        all_found = True
        for last, year in pairs:
            # Try last-name mapping first, then full-name
            key = last_to_key.get((last, year))
            if not key:
                key = full_to_key.get((last, year))
            if key:
                keys.append(key)
            else:
                all_found = False
                failed_keys.append((last, year, inner[:50]))
        if all_found and keys:
            replacement_map[(start, end)] = r'\citep{' + ','.join(keys) + '}'
            converted_count += 1

print(f'Converted: {converted_count}', file=sys.stderr)
print(f'Failed lookups: {len(failed_keys)}', file=sys.stderr)
for fk in failed_keys[:10]:
    print(f'  ({fk[0]!r}, {fk[1]}) in: {fk[2]!r}', file=sys.stderr)

# Apply replacements (end to start)
body_fixed = body
for (start, end), repl in sorted(replacement_map.items(), key=lambda x: x[0][0], reverse=True):
    body_fixed = body_fixed[:start] + repl + body_fixed[end:]

# Convert figure/table references
body_fixed = re.sub(r'\bFigure\s+(\d+)\b', r'\ref{fig:fig\1}', body_fixed)
body_fixed = re.sub(r'\bFig\.\s+(\d+)\b', r'\ref{fig:fig\1}', body_fixed)
body_fixed = re.sub(r'\bTable\s+(\d+)\b', r'\ref{tab:\1}', body_fixed)
body_fixed = re.sub(r'\bEq\.\s+(\d+)\b', r'\ref{eq:\1}', body_fixed)

# Count
cite_count = body_fixed.count(r'\citep{')
ref_count = body_fixed.count(r'\ref{')
print(f'\\citep calls: {cite_count}', file=sys.stderr)
print(f'\\ref calls: {ref_count}', file=sys.stderr)

# Check sections
for sec in ['Discussion', 'Conclusion', 'Introduction', 'Results', 'Materials and methods']:
    marker = rf'\section{{{sec}}}'
    print(f'  {"OK" if marker in body_fixed else "MISSING"}: {marker}', file=sys.stderr)

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(body_fixed)
print(f'Written to {out_path}', file=sys.stderr)
