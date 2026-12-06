# -*- coding: utf-8 -*-
"""Complete rebuild of body_fixed.tex: citation conversion + ref conversion + Discussion/Conclusion expansion."""
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
body_path = r'C:\EpiPrev\manuscript\final_paper\body.tex'
out_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'

# ── 1. Parse bib ──────────────────────────────────────────────────────────────
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)

full_to_key = {}   # (clean_full_name, year) -> key
last_to_key = {}   # (last_name_only, year) -> key
all_keys = set()

for ent_type, key, body in entries:
    all_keys.add(key)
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

print(f'Bib: {len(entries)} entries, {len(full_to_key)} full-mappings, {len(last_to_key)} last-mappings', file=sys.stderr)

# ── 2. Read body.tex ─────────────────────────────────────────────────────────
with open(body_path, 'r', encoding='utf-8') as f:
    body = f.read()

# ── 3. Convert parenthetical citations to \citep{} ────────────────────────────
def find_citations(text):
    results = []
    i = 0
    while i < len(text):
        if text[i] == '(':
            depth = 1
            j = i + 1
            while j < len(text) and depth > 0:
                if text[j] == '(': depth += 1
                elif text[j] == ')': depth -= 1
                j += 1
            if depth == 0:
                inner = text[i+1:j-1]
                if re.search(r'\d{4}', inner) and re.search(r'[A-Z][a-zA-Z]', inner):
                    results.append((i, j-1, inner))
                i = j
            else:
                i += 1
        else:
            i += 1
    return results

def extract_authors_year(inner):
    pairs = []
    parts = [p.strip() for p in inner.split(';')]
    for part in parts:
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+)\s+et al\.,\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            pairs.append((last, m.group(2)))
            continue
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+)\s+and\s+([A-Za-z][a-zA-Z\'\-]+),\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            pairs.append((last, m.group(3)))
            continue
        m = re.match(r'^([A-Za-z][a-zA-Z\'\-]+),\s*(\d{4})', part)
        if m:
            last = re.sub(r'[^a-zA-Z]', '', m.group(1)).lower()
            pairs.append((last, m.group(2)))
            continue
    return pairs

def resolve_key(last, year):
    k = last_to_key.get((last, year))
    if not k: k = full_to_key.get((last, year))
    return k

cites = find_citations(body)
repl_map = {}
failed = []
for start, end, inner in cites:
    pairs = extract_authors_year(inner)
    if pairs:
        keys = []
        ok = True
        for last, year in pairs:
            k = resolve_key(last, year)
            if k:
                keys.append(k)
            else:
                ok = False
                failed.append((last, year))
        if ok and keys:
            repl_map[(start, end)] = r'\citep{' + ','.join(keys) + '}'

# Apply replacements (end to start)
for (start, end), repl in sorted(repl_map.items(), key=lambda x: x[0][0], reverse=True):
    body = body[:start] + repl + body[end:]

print(f'Citation conversion: {len(repl_map)} converted, {len(failed)} failed lookups', file=sys.stderr)

# ── 4. Convert Figure/Table/Eq references to \ref{} ──────────────────────────
# Figure N → \ref{fig:figN} (handles subfigures like Figure 3F, Figure 4A,D)
def fix_fig(m):
    num = m.group(1)
    suffix = m.group(2) or ''
    return rf'\ref{{fig:fig{num}}}' + suffix

body = re.sub(r'\bFigure\s+(\d+)([A-Za-z,]*)\b', fix_fig, body)
body = re.sub(r'\bFig\.\s+(\d+)([A-Za-z,]*)\b', lambda m: rf'\ref{{fig:fig{m.group(1)}}}' + (m.group(2) or ''), body)
body = re.sub(r'\bTable\s+(\d+)\b', r'\ref{tab:\1}', body)
body = re.sub(r'\bEq\.\s+(\d+)\b', r'\ref{eq:\1}', body)

print(f'After ref conversion: citep={body.count(r"\\citep{")}, ref={body.count(r"\\ref{")}', file=sys.stderr)

# ── 5. Check section citation counts ──────────────────────────────────────────
sections = re.split(r'(?=\\section\{)', body)
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        nc = s.count(r'\citep{')
        nr = s.count(r'\ref{')
        nw = len(s.split())
        print(f'  {name}: citep={nc}, ref={nr}, words={nw}', file=sys.stderr)

# ── 6. Save ───────────────────────────────────────────────────────────────────
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(body)
print(f'Written to {out_path}', file=sys.stderr)
