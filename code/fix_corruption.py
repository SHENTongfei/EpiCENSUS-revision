# -*- coding: utf-8 -*-
"""Fix mechanical corruption in body_fixed.tex before prose polish:
- ef{tab:N} -> \ref{tab:N}
- remove duplicate citation keys within citep groups
- remove duplicated Discussion paragraphs (the leftover expansion block)
"""
import re

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# 1. Fix corrupted \ref -> 'ef'
n_ref = text.count('ef{tab:')
text = text.replace('ef{tab:', '\\ref{tab:')
n_fig = text.count('ef{fig:')
text = text.replace('ef{fig:', '\\ref{fig:')
print(f'Fixed ef{{tab:}} -> \\ref{{tab:}}: {n_ref}')
print(f'Fixed ef{{fig:}} -> \\ref{{fig:}}: {n_fig}')

# 2. Deduplicate citation keys within each citep group
def dedup(m):
    keys = [k.strip() for k in m.group(1).split(',')]
    seen, out = set(), []
    for k in keys:
        if k and k not in seen:
            seen.add(k)
            out.append(k)
    return '\\citep{' + ','.join(out) + '}'
before = len(text)
text = re.sub(r'\\citep\{([^}]+)\}', dedup, text)
print(f'citep groups deduped (chars {before} -> {len(text)})')

# 3. Remove leftover duplicated Discussion paragraphs.
# The expansion script appended a second block after para "application horizon".
# Remove paragraphs that duplicate earlier ones (same first 60 chars), within Discussion.
# Strategy: remove the second+ occurrence of any paragraph whose normalized start matches an earlier one.
disc_start = text.find(r'\section{Discussion}')
disc_end = text.find(r'\section{Materials and methods}')
if disc_start >= 0 and disc_end > 0:
    disc = text[disc_start:disc_end]
    paras = disc.split('\n\n')
    seen = {}
    kept = []
    removed = 0
    for p in paras:
        # normalize: strip leading whitespace, take first 70 chars, drop digits
        norm = re.sub(r'\s+', ' ', p.strip())[:70]
        norm = re.sub(r'\d', '0', norm)
        if norm in seen and len(p.strip()) > 150:
            removed += 1
            continue
        seen[norm] = True
        kept.append(p)
    new_disc = '\n\n'.join(kept)
    text = text[:disc_start] + new_disc + text[disc_end:]
    print(f'Discussion dedup: {removed} paragraphs removed, {len(paras)} -> {len(kept)}')

with open(path, 'w', encoding='utf-8') as f:
    f.write(text)

# verify
citep = len(re.findall(r'\\citep\{[^}]+\}', text))
ref = len(re.findall(r'\\ref\{[^}]+\}', text))
bad = len(re.findall(r'(?<!\\\\)ref\{tab:', text))
print(f'After fix: citep={citep}, ref={ref}, leftover bad refs={bad}')
