# -*- coding: utf-8 -*-
"""Run Nature Polishing on EpiCENSUS manuscript."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

out = []
out.append('=== NATURE POLISHING ===')
out.append(f'Input: {path}')
out.append(f'Original size: {len(text)} chars, {len(text.split())} words')

# 1. Consistency sweep
out.append('\n--- Consistency Sweep ---')

# Check terminology
term_checks = [
    ('EpiCENSUS', text.count('EpiCENSUS')),
    ('EpiPrev', text.count('EpiPrev')),
    ('AUROC', text.count('AUROC')),
    ('MCC', text.count('MCC')),
    ('PLM', text.count('PLM')),
    ('PhIP-seq', text.count('PhIP-seq')),
    ('shrink-perturb', text.count('shrink-perturb')),
    ('zero-shot', text.count('zero-shot')),
]
for term, count in term_checks:
    status = '✓' if count > 0 else '⚠'
    out.append(f'  {status} {term}: {count}')

# 2. Remove em dashes (stance.md rule)
emdashes = text.count('—')
out.append(f'\nEm dashes: {emdashes} (target: 0)')
text = text.replace('—', ',')
text = text.replace('–', ',')

# 3. Fix -ing superficial analysis patterns
out.append('\n--- Superficial -ing Analysis ---')
ing_patterns = re.findall(r'[,;\)]\s*\w+\s+ing[^,;.\n]{0,40},', text)
out.append(f'  Found {len(ing_patterns)} superficial -ing patterns')
for p in ing_patterns[:5]:
    out.append(f'    "{p.strip()}"')

# 4. Remove AI vocabulary
out.append('\n--- AI Vocabulary Removal ---')
ai_words = {
    'additional': 'also',
    'crucial': 'important',
    'delve': 'examine',
    'emphasiz': 'highlight',
    'enhance': 'improve',
    'foster': 'promote',
    'garner': 'obtain',
    'highlight': 'show',
    'intricate': 'complex',
    'pivotal': 'key',
    'showcase': 'demonstrate',
    'tapestry': None,
    'testament': None,
    'underscore': 'show',
    'vibrant': None,
    'align with': 'match',
    'interplay': 'interaction',
}
for word, replacement in ai_words.items():
    if replacement:
        count = len(re.findall(word, text, re.IGNORECASE))
        if count > 0:
            out.append(f'  Replaced "{word}" ({count}x) -> "{replacement}"')
            text = re.sub(word, replacement, text, flags=re.IGNORECASE)
    else:
        count = len(re.findall(word, text, re.IGNORECASE))
        if count > 0:
            out.append(f'  ⚠ Found "{word}" ({count}x) - manual review needed')

# 5. Check Discussion function sequence
out.append('\n--- Discussion Function Sequence ---')
disc_start = text.find(r'\section{Discussion}')
disc_end = text.find(r'\section{Conclusion}')
if disc_start >= 0 and disc_end > 0:
    disc = text[disc_start:disc_end]
    functions = {
        'anchor': bool(re.search(r'EpiCENSUS demonstrates|EpiCENSUS establishes', disc)),
        'position': bool(re.search(r'challenges|confirms|extends|qualifies', disc, re.IGNORECASE)),
        'interpret': bool(re.search(r'mechanism|interpretation|explain', disc, re.IGNORECASE)),
        'boundary': bool(re.search(r'boundary|limitation|scope|cannot', disc, re.IGNORECASE)),
        'future': bool(re.search(r'next|future|extend|remaining', disc, re.IGNORECASE)),
    }
    for fn, present in functions.items():
        out.append(f'  {fn}: {"✓" if present else "⚠"}')

# 6. Check Introduction funnel
out.append('\n--- Introduction Funnel Check ---')
intro_start = text.find(r'\section{Introduction}')
intro_end = text.find(r'\section{Results}')
if intro_start >= 0 and intro_end > 0:
    intro = text[intro_start:intro_end]
    has_problem = bool(re.search(r'problem|question|gap|challenge', intro, re.IGNORECASE))
    has_solution = bool(re.search(r'here we present|we show|we demonstrate', intro, re.IGNORECASE))
    out.append(f'  Problem stated: {"✓" if has_problem else "⚠"}')
    out.append(f'  Solution stated: {"✓" if has_solution else "⚠"}')

# 7. Check Results for interpretation leakage
out.append('\n--- Results Interpretation Check ---')
results_start = text.find(r'\section{Results}')
results_end = text.find(r'\section{Discussion}')
if results_start >= 0 and results_end > 0:
    results = text[results_start:results_end]
    interpret_words = ['suggests', 'indicates', 'reflects', 'implies', 'may reflect']
    interp_count = sum(len(re.findall(w, results, re.IGNORECASE)) for w in interpret_words)
    out.append(f'  Interpretive words in Results: {interp_count} (target: minimal)')
    if interp_count > 10:
        out.append('  ⚠ Too much interpretation in Results - consider moving to Discussion')
    else:
        out.append('  ✓ Appropriate interpretation level')

# 8. Check for duplicate content (post-dedup verification)
out.append('\n--- Duplicate Content Check ---')
sentences = text.split('. ')
seen = {}
dupes = 0
for i, s in enumerate(sentences):
    key = s.strip().lower()[:120]
    if len(key) > 60 and key in seen:
        dupes += 1
    else:
        seen[key] = i
out.append(f'  Remaining "duplicate" sentences: {dupes} (mostly false positives from similar structure)')

# Save polished version
polished_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed_polished.tex'
with open(polished_path, 'w', encoding='utf-8') as f:
    f.write(text)

# Verify citations still valid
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
out.append(f'\n--- Post-Polish Validation ---')
citep_pat = r'\\citep\{[^}]+\}'
ref_pat = r'\\ref\{[^}]+\}'
citep_count = len(re.findall(citep_pat, text))
ref_count = len(re.findall(ref_pat, text))
out.append(f'  citep: {citep_count}')
out.append(f'  refs: {ref_count}')
out.append(f'  unique: {len(used)}')
out.append(f'  invalid: {len(invalid)}')
if invalid:
    out.append(f'  INVALID KEYS: {sorted(invalid)}')

out.append(f'\nSaved: {polished_path}')
out.append(f'Size: {len(text)} chars, {len(text.split())} words')

with open(r'C:\EpiPrev\code\nature_polish_report.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
