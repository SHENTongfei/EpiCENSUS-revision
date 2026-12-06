# -*- coding: utf-8 -*-
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

# === INTRO: currently 26+2=28 citep calls, need 30+ ===
# Already added Wallace202095 and expanded conclusions para
# Let's add 2 more to intro

# Expand the PLM paragraph - add Hayes citation
text = text.replace(
    r'yet its application to population-level immunological readouts remains unexplored \citep{HayesThomas202594,Gawlikowski202366,Abdar202190}.',
    r'yet its application to population-level immunological readouts remains unexplored \citep{HayesThomas202594,Gawlikowski202366,Abdar202190,Tan202293,Yosinski201488}.'
)

# Expand contributions paragraph
text = text.replace(
    r'explaining simultaneously why the model transfers across cohorts and why naive pretraining alone fails.',
    r'explaining simultaneously why the model transfers across cohorts and why naive pretraining alone fails \citep{Ash2020warm,Hie2023111}.'
)

# === METHODS: currently 15, target 12 ===
# Find methods section and trim
m_start = text.find(r'\section{Materials and methods}')
m_end = text.find(r'\section{Conclusion}')
methods_text = text[m_start:m_end] if m_end > 0 else text[m_start:]

# List all citep in methods
methods_cites = re.findall(r'citep\{[^}]+\}', methods_text)
print(f'Methods has {len(methods_cites)} citep calls', file=sys.stderr)
for c in methods_cites:
    print(f'  {c}', file=sys.stderr)

# Targeted trims: remove Breiman, Friedman, Cortes (keep just names)
# and reduce some other citations
text = text.replace(
    r'random forest \citep{Breiman200168}, gradient boosting \citep{Friedman200169}, support vector machines \citep{Cortes199571}',
    r'random forest, gradient boosting, and support vector machines'
)
print('Trimmed ML baselines', file=sys.stderr)

# Reduce sklearn citation
text = text.replace(
    r'scikit-learn \citep{Pedregosa201270,Johnson201987}',
    r'scikit-learn \citep{Pedregosa201270}'
)
print('Trimmed sklearn', file=sys.stderr)

# === CONCLUSION: currently 7, target 9 ===
c_start = text.find(r'\section{Conclusion}')
if c_start >= 0:
    c_text = text[c_start:]
    c_cites = re.findall(r'citep\{[^}]+\}', c_text)
    print(f'Conclusion has {len(c_cites)} citep', file=sys.stderr)
    for c in c_cites:
        print(f'  {c}', file=sys.stderr)

# Add citations to conclusion
text = text.replace(
    r'internalizes experimentally defined antibody-epitope landscapes \citep{Starr202005,Greaney202111,Robbiani202045,Gaebler202146,Wang202147}, exposes ',
    r'internalizes experimentally defined antibody-epitope landscapes \citep{Starr202005,Greaney202111,Robbiani202045,Gaebler202146,Wang202147,Pinto202044,Barnes202027}, exposes '
)
print('Expanded conclusion DMS citation', file=sys.stderr)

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
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_v8.tex', 'w', encoding='utf-8') as f:
    f.write(text)
print('\nSaved body_fixed_v8.tex', file=sys.stderr)
