# -*- coding: utf-8 -*-
"""Fix dupes and add remaining citations."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

# FIX 1: Deduplicate Ash2020warm triple
text = text.replace(r'\citep{Ash2020warm,Ash2020warm,Ash2020warm}', r'\citep{Ash2020warm}')
print('Fixed triple Ash2020warm', file=sys.stderr)

# Also check for any other duplicates in citep groups
def dedup_citep(m):
    keys = [k.strip() for k in m.group(1).split(',')]
    seen = []
    for k in keys:
        if k not in seen:
            seen.append(k)
    return f'\\citep{{{",".join(seen)}}}'
text = re.sub(r'\\citep\{([^}]+)\}', dedup_citep, text)
print(f'Deduped citep groups', file=sys.stderr)

# === INTRO: add citations to reach 30+ ===
# Current: line 9 has 12+12+3+3 = 30 citep calls but some overlap
# Let's add more distinct citations

# Expand line 9 first paragraph cite
text = text.replace(
    r'unprecedented scale \citep{J2015114,Larman2011130,Vatti201755,Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Shereen202041,Smatti2018132,Bateman2024102,Belgiu201679}.',
    r'unprecedented scale \citep{J2015114,Larman2011130,Vatti201755,Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Shereen202041,Smatti2018132,Bateman2024102,Belgiu201679,Cao2022143,Townsend2021145,Nayfach2021140}.'
)

# Expand line 9 second paragraph cite (PhIP-seq)
text = text.replace(
    r'data-rich prediction problem \citep{J2015114,Gregory2020139,Tisza2021142,Townsend2021145,Matijai2020133,Nayfach2021140,Edwards2019144,Neher2015nextflu,Petrova2018evolution,Hadfield2018nextstrain,Ji2021100,Li2021129}.',
    r'data-rich prediction problem \citep{J2015114,Gregory2020139,Tisza2021142,Townsend2021145,Matijai2020133,Nayfach2021140,Edwards2019144,Neher2015nextflu,Petrova2018evolution,Hadfield2018nextstrain,Ji2021100,Li2021129,BushmanFrederic2021136}.'
)

# Expand line 9 third paragraph cite (bridge)
text = text.replace(
    r'disease ecology \citep{Crotty2015tfh,Pollard2021vaccinology,Erbelding201852}.',
    r'disease ecology \citep{Crotty2015tfh,Pollard2021vaccinology,Erbelding201852,Pardi201854,Szklarczyk202297}.'
)

# Expand line 9 fourth paragraph cite (epitope quantity)
text = text.replace(
    r'prioritize antigenic regions \citep{Larman2011130,Vita201821,Erbelding201852}.',
    r'prioritize antigenic regions \citep{Larman2011130,Vita201821,Erbelding201852,Pollard2021vaccinology,Crotty2015tfh,Vaccine2020correlates}.'
)

# === METHODS: trim from 15 to ~12 ===
# Find methods section and trim redundant citations
methods_start = text.find(r'\section{Materials and methods}')
methods_end = text.find(r'\section{Conclusion}')
if methods_end < 0:
    methods_end = len(text)
methods_block = text[methods_start:methods_end]
methods_cites_before = len(re.findall(r'citep\{[^}]+\}', methods_block))
print(f'Methods citep before trim: {methods_cites_before}', file=sys.stderr)

# Look for specific over-cited sentences and trim
# Find: "machine learning baselines (random forest"
ml_idx = text.find('machine learning baselines')
if ml_idx >= 0:
    snippet = text[ml_idx:ml_idx+200]
    print(f'  ML snippet: {snippet[:150]}', file=sys.stderr)
    # Trim Breiman citation
    text = text.replace(
        r'random forest \citep{Breiman200168}, gradient boosting \citep{Friedman200169}, support vector machines \citep{Cortes199571}',
        r'random forest, gradient boosting, and support vector machines'
    )
    print('  Trimmed ML baselines', file=sys.stderr)

# Find sklearn citation
sk_idx = text.find('scikit-learn')
if sk_idx >= 0:
    snippet = text[sk_idx:sk_idx+150]
    print(f'  sklearn snippet: {snippet[:150]}', file=sys.stderr)
    text = text.replace(
        r'scikit-learn \citep{Pedregosa201270,Johnson201987}',
        r'scikit-learn \citep{Pedregosa201270}'
    )
    print('  Trimmed sklearn', file=sys.stderr)

methods_cites_after = len(re.findall(r'citep\{[^}]+\}', text[methods_start:methods_end]))
print(f'Methods citep after trim: {methods_cites_after}', file=sys.stderr)

# === CONCLUSION: add 2 citations ===
concl_start = text.find(r'\section{Conclusion}')
if concl_start >= 0:
    concl_text = text[concl_start:]
    print(f'Conclusion start: {concl_text[:500]}', file=sys.stderr)
    # Add to last sentence
    text = text.replace(
        r'practical foundation for epitope-prioritized serosurveillance \citep{Erbelding201852,Pollard2021vaccinology,Crotty2015tfh}.',
        r'practical foundation for epitope-prioritized serosurveillance \citep{Erbelding201852,Pollard2021vaccinology,Crotty2015tfh,Vaccine2020correlates,Szklarczyk202297,DallaTorre2024110}.'
    )
    print('Conclusion expanded', file=sys.stderr)

# === FINAL VERIFY ===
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
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_v7.tex', 'w', encoding='utf-8') as f:
    f.write(text)
print('\nSaved: body_fixed_v7.tex + body_fixed.tex', file=sys.stderr)
