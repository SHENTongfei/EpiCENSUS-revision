# -*- coding: utf-8 -*-
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

# === TARGETED EDITS ===

# 1. Intro: add 2 more unique citations to reach 30+
# Expand the PLM pretraining paragraph (line 15)
text = text.replace(
    r'Abraham201489,Aibar201720,Alzubaidi202198}. Deep learning',
    r'Abraham201489,Aibar201720,Alzubaidi202198,Theodoris2023104}. Deep learning'
)
print('Intro: added Theodoris2023104', file=sys.stderr)

# 2. Methods: trim from 15 to 12
# a. Remove duplicate LinZeming202396 in encoder stack (keep one)
# Find and fix: "ESM2-650M, ESM2-150M, and ESM2-35M \citep{LinZeming202396}, Ankh \citep{ElnaggarAhmed202395}, and ESM2-3B \citep{LinZeming202396}"
text = text.replace(
    r'ESM2-650M, ESM2-150M, and ESM2-35M \citep{LinZeming202396}, Ankh \citep{ElnaggarAhmed202395}, and ESM2-3B \citep{LinZeming202396}',
    r'ESM2-650M, ESM2-150M, and ESM2-35M \citep{LinZeming202396}, Ankh \citep{ElnaggarAhmed202395}, and ESM2-3B'
)
print('Methods: removed duplicate LinZeming202396', file=sys.stderr)

# b. Remove Pedregosa201270 from line 45 (redundant with line 18)
text = text.replace(
    r'protocol (hfc pretraining plus 20\% calibration) as previously described for this data family \citep{Pedregosa201270}.',
    r'protocol (hfc pretraining plus 20\% calibration) as previously described for this data family.'
)
print('Methods: removed Pedregosa201270', file=sys.stderr)

# c. Remove Kringelum201230 from line 67 (not relevant to public epitope overlap)
text = text.replace(
    r'Public-epitope overlap is computed by exact string matching between PEDS wildtypes and VRC2 peptides \citep{Kringelum201230,Vita201821}.',
    r'Public-epitope overlap is computed by exact string matching between PEDS wildtypes and VRC2 peptides \citep{Vita201821}.'
)
print('Methods: removed Kringelum201230', file=sys.stderr)

# 3. Conclusion: add 2 more citations to reach 9
text = text.replace(
    r'concrete, testable hypotheses about how populations recognize peptide antigens \citep{Briney201951,Chen201853,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041,Vatti201755,Africa2021126,Erbelding201852}.',
    r'concrete, testable hypotheses about how populations recognize peptide antigens \citep{Briney201951,Chen201853,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041,Vatti201755,Africa2021126,Erbelding201852,Pollard2021vaccinology,Crotty2015tfh}.'
)
print('Conclusion: added Pollard2021vaccinology, Crotty2015tfh', file=sys.stderr)

# === VERIFY ===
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
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_v10.tex', 'w', encoding='utf-8') as f:
    f.write(text)
print('\nSaved body_fixed_v10.tex', file=sys.stderr)
