# -*- coding: utf-8 -*-
"""Remove duplicate paragraphs from Discussion section."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# Find Discussion section
disc_start = text.find(r'\section{Discussion}')
disc_end = text.find(r'\section{Conclusion}')
if disc_end < 0:
    disc_end = len(text)

discussion = text[disc_start:disc_end]

# Split into paragraphs
paragraphs = discussion.split('\n\n')
out = []
out.append(f'Discussion has {len(paragraphs)} paragraphs before dedup')

# Identify duplicate paragraphs
seen = {}
to_remove = set()
for i, p in enumerate(paragraphs):
    key = p.strip()[:200]
    if key in seen and len(p.strip()) > 100:
        to_remove.add(i)
        out.append(f'Remove para {i+1} (dup of {seen[key]+1}): "{p[:80]}..."')
    else:
        seen[key] = i

# Remove duplicates by rebuilding
kept = [p for i, p in enumerate(paragraphs) if i not in to_remove]
new_discussion = '\n\n'.join(kept)

out.append(f'\nAfter dedup: {len(kept)} paragraphs (removed {len(to_remove)})')

# Replace in main text
new_text = text[:disc_start] + new_discussion + text[disc_end:]

# Verify no more duplicates
new_paragraphs = new_discussion.split('\n\n')
new_seen = {}
new_dupes = 0
for i, p in enumerate(new_paragraphs):
    key = p.strip()[:200]
    if key in new_seen and len(p.strip()) > 100:
        new_dupes += 1
    else:
        new_seen[key] = i
out.append(f'Verification: {new_dupes} remaining duplicates')

# Write
with open(path, 'w', encoding='utf-8') as f:
    f.write(new_text)
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_v11.tex', 'w', encoding='utf-8') as f:
    f.write(new_text)
print('\n'.join(out))

# Final stats
used = set()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()))
for m in re.findall(r'citep\{([^}]+)\}', new_text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)
invalid = used - bib_keys
citep = len(re.findall(r'\\citep\{[^}]+\}', new_text))
refs = len(re.findall(r'\\ref\{[^}]+\}', new_text))
out2 = [f'Final: citep={citep}, unique={len(used)}, refs={refs}, invalid={len(invalid)}']
if invalid:
    out2.append(f'Invalid: {sorted(invalid)}')
print('\n'.join(out2))
