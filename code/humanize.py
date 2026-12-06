# -*- coding: utf-8 -*-
"""Humanize: Remove AI writing patterns from EpiCENSUS manuscript."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed_polished.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

out = []
out.append('=== HUMANIZE: Remove AI Writing Patterns ===')
out.append(f'Input: {path}')
out.append(f'Original: {len(text)} chars, {len(text.split())} words')

# 1. Remove promotional/inflated language
promotional = {
    'at unprecedented scale': '',
    'a central question': 'a question',
    'deserve emphasis': 'matter',
    'strikingly stable': 'stable',
    'vastly superior': 'better',
    'remarkably': '',
    'significantly': '',  # remove unless followed by statistical test
    'undeniably': '',
    'extraordinary': 'notable',
    'groundbreaking': 'novel',
    'game-changing': None,
    'paradigm shift': None,
    'breakthrough': 'advance',
    'state-of-the-art': 'current best',
}

for phrase, replacement in promotional.items():
    if replacement is None:
        count = len(re.findall(re.escape(phrase), text, re.IGNORECASE))
        if count > 0:
            out.append(f'  ⚠ "{phrase}" ({count}x) - manual review')
    else:
        count = len(re.findall(re.escape(phrase), text, re.IGNORECASE))
        if count > 0:
            text = re.sub(re.escape(phrase), replacement, text, flags=re.IGNORECASE)
            out.append(f'  Replaced "{phrase}" ({count}x) -> "{replacement}"')

# 2. Remove rule-of-three overuse
# Pattern: "X, Y, and Z" where Z is vague
out.append(f'\n--- Rule of Three Check ---')
rule3 = re.findall(r'\b\w+,\s*\w+,\s*and\s+\w+\b', text)
out.append(f'  Found {len(rule3)} three-item lists (review for AI pattern)')

# 3. Remove negative parallelisms
out.append(f'\n--- Negative Parallelism Check ---')
neg_parallel = re.findall(r'not just.*but also|not only.*but also', text, re.IGNORECASE)
out.append(f'  Found {len(neg_parallel)} "not just...but also" patterns')

# 4. Remove vague attributions
out.append(f'\n--- Vague Attribution Check ---')
vague_attrs = ['Experts believe', 'Studies show', 'Research indicates', 'It is well known']
for va in vague_attrs:
    c = len(re.findall(va, text, re.IGNORECASE))
    if c > 0:
        out.append(f'  ⚠ "{va}": {c}x')

# 5. Check for excessive hedging
out.append(f'\n--- Hedging Check ---')
hedging = ['may perhaps', 'might possibly', 'could potentially', 'would likely']
for h in hedging:
    c = len(re.findall(h, text, re.IGNORECASE))
    if c > 0:
        out.append(f'  ⚠ "{h}": {c}x (stacked hedges)')

# 6. Check for filler phrases
out.append(f'\n--- Filler Phrase Check ---')
fillers = [
    ('In order to', 'To'),
    ('Due to the fact that', 'Because'),
    ('At this point in time', 'Now'),
    ('It is important to note that', ''),
    ('It should be noted that', ''),
    ('It is worth mentioning that', ''),
]
for filler, replacement in fillers:
    c = len(re.findall(re.escape(filler), text, re.IGNORECASE))
    if c > 0:
        text = re.sub(re.escape(filler), replacement, text, flags=re.IGNORECASE)
        out.append(f'  Replaced "{filler}" ({c}x) -> "{replacement}"')

# 7. Check sentence length variation
sentences = re.split(r'[.!?]+\s+', text)
lengths = [len(s.split()) for s in sentences if len(s.split()) > 5]
if lengths:
    avg_len = sum(lengths) / len(lengths)
    out.append(f'\n--- Sentence Length ---')
    out.append(f'  Average: {avg_len:.1f} words/sentence')
    out.append(f'  Min: {min(lengths)}, Max: {max(lengths)}')
    if max(lengths) > 50:
        out.append(f'  ⚠ Long sentences detected (>{50} words) - consider splitting')

# 8. Final validation
out.append(f'\n--- Post-Humanize Validation ---')
bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)
invalid = used - bib_keys
citep_count = len(re.findall(r'\\citep\{[^}]+\}', text))
out.append(f'  citep: {citep_count}')
out.append(f'  unique: {len(used)}')
out.append(f'  invalid: {len(invalid)}')

# Save
humanized_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed_humanized.tex'
with open(humanized_path, 'w', encoding='utf-8') as f:
    f.write(text)
out.append(f'\nSaved: {humanized_path}')

with open(r'C:\EpiPrev\code\humanize_report.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
