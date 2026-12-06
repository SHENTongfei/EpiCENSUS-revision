# -*- coding: utf-8 -*-
"""Consistency sweep for EpiCENSUS manuscript."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

out = []

# === TERM VARIANTS (simple substring search) ===
term_checks = [
    ('EpiCENSUS vs EpiPrev', ['EpiCENSUS', 'EpiPrev']),
    ('AUROC vs auc', ['AUROC', 'auc', 'area under the receiver']),
    ('MCC lowercase', ['MCC', 'mcc']),
    ('shrink-perturb variants', ['shrink-perturb', 'shrink perturb']),
    ('zero-shot variants', ['zero-shot', 'zero shot']),
]

for name, terms in term_checks:
    counts = {t: text.count(t) for t in terms}
    out.append(f'{name}: {counts}')

# Acronym definitions
defs = [
    ('AUROC', 'area under the receiver operating characteristic curve'),
    ('MCC', 'Matthews correlation coefficient'),
    ('EF@10', 'enrichment factor at 10%'),
    ('PLM', 'protein language model'),
    ('PhIP-seq', 'phage-immunoprecipitation sequencing'),
    ('SHAP', 'SHapley Additive exPlanations'),
    ('DMS', 'deep mutational scanning'),
    ('IG', 'integrated gradients'),
]

for acr, defn in defs:
    def_pos = text.find(defn)
    first_use = text.find(acr)
    if def_pos >= 0:
        if def_pos < first_use:
            out.append(f'  {acr}: defined before use ✓')
        else:
            out.append(f'  {acr}: FIRST USE at pos {first_use}, definition at {def_pos} ⚠')
    else:
        out.append(f'  {acr}: NO DEFINITION ⚠')

# Key numbers check
key_nums = [
    ('0.8615', 'internal'),
    ('0.8917', 'VRC2'),
    ('0.8597', 'MyImm'),
    ('0.9271', 'within-seg'),
    ('0.7069', 'zero-shot'),
    ('0.1425', 'codon rho'),
    ('46070', 'total peptides (no comma)'),
    ('7226', 'VRC2 count (no comma)'),
    ('15000', 'MyImm count (no comma)'),
    ('544', 'segments'),
    ('439', 'samples'),
    ('5.5', 'enrichment'),
]

for num, desc in key_nums:
    count = text.count(num)
    status = '✓' if count <= 2 else '⚠'
    out.append(f'  {num} ({desc}): {count}x {status}')

# Duplicate sentences check
sentences = re.split(r'(?<=[.!?])\s+', text)
seen = {}
dupes = []
for i, s in enumerate(sentences):
    key = s.strip().lower()[:150]
    if len(key) > 80 and key in seen:
        dupes.append((seen[key], i, key[:100]))
    else:
        seen[key] = i
if dupes:
    out.append(f'\n⚠ Duplicate sentences: {len(dupes)}')
    for a, b, s in dupes[:5]:
        out.append(f'  Sent {a+1} ≈ Sent {b+1}')
else:
    out.append('\n✓ No duplicate sentences')

# Em dashes
emdashes = text.count('—')
out.append(f'\nEm dashes: {emdashes}')

# AI vocabulary check
ai_words = ['additional', 'crucial', 'delve', 'emphasiz', 'enhanc', 'foster',
            'garner', 'highlight', 'intricate', 'pivotal', 'showcase', 'tapestry',
            'testament', 'underscore', 'vibrant', 'align with', 'interplay']
total_ai = sum(text.count(w) + text.count(w.capitalize()) + len(re.findall(w + r'\w*', text)) for w in ai_words)
out.append(f'AI vocabulary hits: ~{total_ai}')

# Discussion tense
disc_start = text.find(r'\section{Discussion}')
disc_end = text.find(r'\section{Conclusion}')
if disc_start >= 0:
    disc_end = disc_end if disc_end > 0 else len(text)
    disc = text[disc_start:disc_end]
    past = len(re.findall(r'\b(was|were|reached|showed|demonstrated|established|internalized|tracked|exposed|revealed|identified)\b', disc))
    present = len(re.findall(r'\b(demonstrates|shows|establishes|internalizes|tracks|exposes|reveals|identifies|provides|suggests|indicates)\b', disc))
    out.append(f'\nDiscussion tense: past={past}, present={present}')

# Check for "Additionally" / "Moreover" / "Furthermore" overuse
transitions = ['Additionally', 'Moreover', 'Furthermore', 'In addition', 'Notably']
for t in transitions:
    c = len(re.findall(t, text, re.IGNORECASE))
    if c > 0:
        out.append(f'  Transition "{t}": {c}x')

# Discussion function audit (from discussion-argument-language.md)
out.append('\n=== Discussion Function Audit ===')
# Anchor
has_anchor = bool(re.search(r'EpiCENSUS demonstrates|EpiCENSUS establishes|EpiCENSUS turns', disc if 'disc' in dir() else text))
out.append(f'  Anchor (central finding): {"✓" if has_anchor else "⚠"}')
# Position
has_position = bool(re.search(r'challenges|confirms|extends|qualifies|connects', disc if 'disc' in dir() else text, re.IGNORECASE))
out.append(f'  Position (relation to field): {"✓" if has_position else "⚠"}')
# Interpretation
has_interp = bool(re.search(r'mechanism|interpretation|explain|account', disc if 'disc' in dir() else text, re.IGNORECASE))
out.append(f'  Interpretation: {"✓" if has_interp else "⚠"}')
# Boundary/limitation
has_boundary = bool(re.search(r'boundary|limitation|scope|cannot|does not|restricted', disc if 'disc' in dir() else text, re.IGNORECASE))
out.append(f'  Boundary/limitation: {"✓" if has_boundary else "⚠"}')
# Future work
has_future = bool(re.search(r'next|future|extend|remaining', disc if 'disc' in dir() else text, re.IGNORECASE))
out.append(f'  Future work: {"✓" if has_future else "⚠"}')

with open(r'C:\EpiPrev\code\consistency_report.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
