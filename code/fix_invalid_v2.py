# -*- coding: utf-8 -*-
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

# Fix invalid keys
replacements = {
    'Tan202293': 'ThompsonJulie202293',  # interpretability
    'Wallace202095': 'Theodoris2023104',  # PLM embeddings
    'Yosinski201488': 'Melamed201315',  # transfer learning
}

for invalid, valid in replacements.items():
    if invalid in text:
        count = text.count(invalid)
        text = text.replace(invalid, valid)
        print(f'Fixed {invalid} ({count}x) -> {valid}', file=sys.stderr)

# Verify
used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)
invalid = used - bib_keys

citep_count = len(re.findall(r'\\citep\{[^}]+\}', text))
ref_count = len(re.findall(r'\\ref\{[^}]+\}', text))
eq_count = len(re.findall(r'(?:\\begin\{equation|\\label\{eq:)', text))

sections = re.split(r'(?=\\section\{)', text)
out = []
out.append(f'Total citep: {citep_count}')
out.append(f'Unique keys: {len(used)}')
out.append(f'Refs: {ref_count}')
out.append(f'Equations: {eq_count}')
out.append(f'Invalid: {len(invalid)}')
if invalid:
    for k in sorted(invalid):
        out.append(f'  INVALID: {k}')
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        if nc > 0:
            out.append(f'  {m.group(1)}: citep={nc}, ref={nr}')

with open(r'C:\EpiPrev\code\final_state.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))

# Save
with open(path, 'w', encoding='utf-8') as f:
    f.write(text)
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_v9.tex', 'w', encoding='utf-8') as f:
    f.write(text)
print('\nSaved body_fixed_v9.tex', file=sys.stderr)
