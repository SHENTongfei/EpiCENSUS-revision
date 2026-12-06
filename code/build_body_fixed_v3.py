# -*- coding: utf-8 -*-
"""Build body_fixed.tex from clean body.tex with proper \citep{} and \ref{} conversion."""
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
body_path = r'C:\EpiPrev\manuscript\final_paper\body.tex'
out_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'

with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)

# Build (first_author_lower, year) -> key
author_year_key = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym and am:
        year = ym.group(1)
        author = am.group(1).split(' and ')[0].strip()
        # Remove any LaTeX accents for matching
        author_clean = re.sub(r'\\[a-zA-Z]+', '', author)  # strip LaTeX accent commands
        author_clean = re.sub(r'[^a-zA-Z]', '', author_clean).lower()
        author_year_key[(author_clean, year)] = key

print(f'Parsed {len(entries)} entries, {len(author_year_key)} author-year mappings', file=sys.stderr)

with open(body_path, 'r', encoding='utf-8') as f:
    body = f.read()

# Strategy: find all parenthetical citations, match author+year to key, rebuild \citep
def find_citations(text):
    """Find all (author et al., YEAR) or (author and author, YEAR) patterns."""
    results = []
    i = 0
    while i < len(text):
        if text[i] == '(' and i+1 < len(text):
            # Find matching close paren (simple: no nested parens)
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
                # Check if it looks like a citation (contains year pattern)
                if re.search(r'\d{4}', inner):
                    results.append((i, j-1, inner))
                i = j
            else:
                i += 1
        else:
            i += 1
    return results

cites = find_citations(body)
print(f'Found {len(cites)} candidate citation spans', file=sys.stderr)

# For each citation, try to convert to \citep{key1,key2,...}
def extract_authors_year(inner):
    """Extract list of (author_clean, year) from a citation string."""
    pairs = []
    # Split by semicolons for multi-citation
    parts = [p.strip() for p in inner.split(';')]
    for part in parts:
        # Pattern: Author et al., YYYY
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+)\s+et al\.,\s*(\d{4})', part)
        if m:
            author = re.sub(r'\\[a-zA-Z]+', '', m.group(1)).strip()
            author_clean = re.sub(r'[^a-zA-Z]', '', author).lower()
            pairs.append((author_clean, m.group(2)))
            continue
        # Pattern: Author and Author, YYYY
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+)\s+and\s+([A-Za-z][a-zA-Z\'\-]+),\s*(\d{4})', part)
        if m:
            author = re.sub(r'\\[a-zA-Z]+', '', m.group(1)).strip()
            author_clean = re.sub(r'[^a-zA-Z]', '', author).lower()
            pairs.append((author_clean, m.group(3)))
            continue
        # Pattern: Author, YYYY (single)
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+),\s*(\d{4})', part)
        if m:
            author = re.sub(r'\\[a-zA-Z]+', '', m.group(1)).strip()
            author_clean = re.sub(r'[^a-zA-Z]', '', author).lower()
            pairs.append((author_clean, m.group(2)))
            continue
    return pairs

# Process citations
replacement_map = {}  # (start, end) -> replacement text
converted_count = 0
failed_count = 0

for start, end, inner in cites:
    pairs = extract_authors_year(inner)
    if pairs:
        keys = []
        for author_clean, year in pairs:
            key = author_year_key.get((author_clean, year))
            if key:
                keys.append(key)
            else:
                print(f'  NO KEY: ({author_clean!r}, {year}) -> inner={inner[:60]!r}', file=sys.stderr)
                failed_count += 1
        if keys:
            replacement = r'\citep{' + ','.join(keys) + '}'
            replacement_map[(start, end)] = replacement
            converted_count += 1

print(f'Converted: {converted_count}, Failed lookups: {failed_count}', file=sys.stderr)

# Apply replacements (process from end to start to preserve positions)
body_fixed = body
for (start, end), repl in sorted(replacement_map.items(), key=lambda x: x[0][0], reverse=True):
    body_fixed = body_fixed[:start] + repl + body_fixed[end:]

# Convert Figure/Table references
body_fixed = re.sub(r'\bFigure\s+(\d+)\b', r'\ref{fig:fig\1}', body_fixed)
body_fixed = re.sub(r'\bFig\.\s+(\d+)\b', r'\ref{fig:fig\1}', body_fixed)
body_fixed = re.sub(r'\bTable\s+(\d+)\b', r'\ref{tab:\1}', body_fixed)
body_fixed = re.sub(r'\bEq\.\s+(\d+)\b', r'\ref{eq:\1}', body_fixed)

# Check sections
for sec in ['Discussion', 'Conclusion', 'Introduction', 'Results', 'Materials and methods']:
    if rf'\section{{{sec}}}' in body_fixed:
        print(f'  OK: \\section{{{sec}}}', file=sys.stderr)
    else:
        print(f'  MISSING: \\section{{{sec}}}', file=sys.stderr)

# Count
print(f'\\citep calls: {body_fixed.count(r"\citep{")}', file=sys.stderr)
print(f'\\ref calls: {body_fixed.count(r"\ref{")}', file=sys.stderr)

with open(out_path, 'w', encoding='utf-8') as f:
    f.write(body_fixed)

print(f'Written to {out_path}', file=sys.stderr)
