# -*- coding: utf-8 -*-
"""Targeted fixes: Intro+4, Methods-3, Conclusion+2."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

# --- INTRO: add 4 more citations ---
# Find the first paragraph about humoral immune system
# Currently has: \citep{J2015114,Larman2011130,Vatti201755,Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Shereen202041,Smatti2018132,Bateman2024102,Belgiu201679}
# Add 2 more
intro1 = r'\citep{J2015114,Larman2011130,Vatti201755,Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Shereen202041,Smatti2018132,Bateman2024102,Belgiu201679,Cao2022143,Townsend2021145}'
intro1_old = r'\citep{J2015114,Larman2011130,Vatti201755,Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Shereen202041,Smatti2018132,Bateman2024102,Belgiu201679}'
if intro1_old in text:
    text = text.replace(intro1_old, intro1)
    print('Intro para1 expanded', file=sys.stderr)
else:
    print('Intro para1 NOT FOUND', file=sys.stderr)

# Add to the PhIP-seq paragraph
intro2_old = r'\citep{J2015114,Gregory2020139,Tisza2021142,Townsend2021145,Matijai2020133,Nayfach2021140,Edwards2019144,Neher2015nextflu,Petrova2018evolution,Hadfield2018nextstrain,Ji2021100,Li2021129}'
intro2_new = r'\citep{J2015114,Gregory2020139,Tisza2021142,Townsend2021145,Matijai2020133,Nayfach2021140,Edwards2019144,Neher2015nextflu,Petrova2018evolution,Hadfield2018nextstrain,Ji2021100,Li2021129,BushmanFrederic2021136}'
if intro2_old in text:
    text = text.replace(intro2_old, intro2_new)
    print('Intro para2 expanded', file=sys.stderr)
else:
    print('Intro para2 NOT FOUND', file=sys.stderr)

# --- METHODS: trim 3 citations ---
# Find the ML baselines citation
methods_ml = r'machine learning baselines (random forest \citep{Breiman200168}, gradient boosting \citep{Friedman200169}, support vector machines \citep{Cortes199571}),'
methods_ml_short = r'machine learning baselines (random forest, gradient boosting, support vector machines),'
if methods_ml in text:
    text = text.replace(methods_ml, methods_ml_short)
    print('Methods ML trim 1', file=sys.stderr)
else:
    print('Methods ML NOT FOUND', file=sys.stderr)
    # Try alternative
    print(repr(text[text.find('random forest'):text.find('random forest')+200])[:200], file=sys.stderr)

# Trim sklearn citations
methods_sk = r'scikit-learn \citep{Pedregosa201270,Johnson201987}'
methods_sk_short = r'scikit-learn \citep{Pedregosa201270}'
if methods_sk in text:
    text = text.replace(methods_sk, methods_sk_short)
    print('Methods sklearn trim', file=sys.stderr)
else:
    print('Methods sklearn NOT FOUND', file=sys.stderr)

# --- CONCLUSION: add 2 citations ---
concl_old = r'providing a practical foundation for epitope-prioritized serosurveillance \citep{Erbelding201852,Pollard2021vaccinology,Crotty2015tfh}.'
concl_new = r'providing a practical foundation for epitope-prioritized serosurveillance \citep{Erbelding201852,Pollard2021vaccinology,Crotty2015tfh,Vaccine2020correlates,Szklarczyk202297,DallaTorre2024110}.'
if concl_old in text:
    text = text.replace(concl_old, concl_new)
    print('Conclusion expanded', file=sys.stderr)
else:
    print('Conclusion NOT FOUND', file=sys.stderr)
    # Search for it
    idx = text.find('serosurveillance')
    print(repr(text[idx-50:idx+100]), file=sys.stderr)

# === Verify ===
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

# Save checkpoint
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_v6.tex', 'w', encoding='utf-8') as f:
    f.write(text)
print('\nSaved: body_fixed_v6.tex', file=sys.stderr)
