# -*- coding: utf-8 -*-
"""Complete rebuild of body_fixed.tex with proper citation conversion (no stray parens) + ref conversion."""
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
body_path = r'C:\EpiPrev\manuscript\final_paper\body.tex'
out_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'

# ── 1. Parse bib ──────────────────────────────────────────────────────────────
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)

full_to_key = {}
last_to_key = {}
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

print(f'Bib: {len(entries)} entries, {len(last_to_key)} last-name mappings', file=sys.stderr)

# ── 2. Read body ──────────────────────────────────────────────────────────────
with open(body_path, 'r', encoding='utf-8') as f:
    body = f.read()

# ── 3. Convert citations ──────────────────────────────────────────────────────
# Match: (Author et al., YEAR) or (Author and Author, YEAR) or multi with ;
# The ENTIRE parenthesized expression including outer parens gets replaced
def find_and_convert(text):
    result = []
    i = 0
    while i < len(text):
        if text[i] == '(':
            # Find matching close paren
            depth = 1
            j = i + 1
            while j < len(text) and depth > 0:
                if text[j] == '(': depth += 1
                elif text[j] == ')': depth -= 1
                j += 1
            if depth == 0:
                inner = text[i+1:j-1]
                # Check if this looks like a citation
                has_year = bool(re.search(r'\d{4}', inner))
                has_author = bool(re.search(r'[A-Z][a-zA-Z]', inner))
                # Exclude things like (Dolphyn-RF, 0.8295) - these are model descriptions, not citations
                is_citation = has_year and has_author and not re.search(r'\d+\.\d+\s*AUROC|\d+\.\d+\s*MCC|\d+\.\d+\s*AUC', inner)
                if is_citation:
                    # Try to convert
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
                    if pairs:
                        keys = []
                        ok = True
                        for last, year in pairs:
                            k = last_to_key.get((last, year)) or full_to_key.get((last, year))
                            if k:
                                keys.append(k)
                            else:
                                ok = False
                        if ok and keys:
                            result.append(r'\citep{' + ','.join(keys) + '}')
                            i = j
                            continue
                # Not a citation or couldn't convert - keep as-is
                result.append(text[i:j])
                i = j
            else:
                result.append(text[i])
                i += 1
        else:
            result.append(text[i])
            i += 1
    return ''.join(result)

body = find_and_convert(body)
print(f'After citation conversion: {body.count(r"\\citep{")} citep calls', file=sys.stderr)

# ── 4. Convert references ─────────────────────────────────────────────────────
body = re.sub(r'\bFigure\s+(\d+)([A-Za-z,]*)\b',
              lambda m: rf'\ref{{fig:fig{m.group(1)}}}' + (m.group(2) or ''),
              body)
body = re.sub(r'\bFig\.\s+(\d+)([A-Za-z,]*)\b',
              lambda m: rf'\ref{{fig:fig{m.group(1)}}}' + (m.group(2) or ''),
              body)
body = re.sub(r'\bTable\s+(\d+)\b', r'\ref{tab:\1}', body)
body = re.sub(r'\bEq\.\s+(\d+)\b', r'\ref{eq:\1}', body)

print(f'After ref conversion: {body.count(r"\\citep{")} citep, {body.count(r"\\ref{")} ref', file=sys.stderr)

# ── 5. Check section counts ───────────────────────────────────────────────────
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
