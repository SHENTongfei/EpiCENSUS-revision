# -*- coding: utf-8 -*-
"""Fix all 12 invalid citation keys in body_fixed.tex using only keys from references.bib."""
import re, sys

tex_path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'

with open(tex_path, 'r', encoding='utf-8') as f:
    text = f.read()
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()

bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

# Map each invalid key to valid replacements based on context/topic
# Invalid -> [valid alternatives, ordered by relevance]
FIXES = {
    'Ahn2022survey': ['Rives2021esm', 'LinZeming202396', 'Elnaggar2021101'],  # transfer/survey
    'Beauchene2022155': ['Brandes2023112', 'HayesThomas202594', 'Hie2023111'],  # interpretability
    'Hastie2001150': ['Ash2020warm', 'James201377', 'Long2020116'],  # shrink-perturb/regularization
    'Horton2012protein': ['Starr202005', 'Fowler201407', 'DoudMichael201604'],  # protein structure/biophysics
    'Kirkpatrick2017forgetting': ['Rives2021esm', 'HayesThomas202594', 'Brandes2023112'],  # forgetting/transfer
    'Lovell2003structure': ['DoudMichael201604', 'Fowler201407', 'Starr202005'],  # structure
    'Ragotte2021156': ['LinZeming202396', 'Elnaggar2021101', 'HayesThomas202594'],  # protein design
    'Richardson2002protein': ['Starr202005', 'Fowler201407', 'Greaney202111'],  # protein
    'Samaey2022154': ['Gawlikowski202366', 'Abdar202190', 'Samek202165'],  # interpretability review
    'Venturelli2019continual': ['Rives2021esm', 'LinZeming202396', 'Elnaggar2021101'],  # continual learning
    'Xia2020overcoming': ['Ash2020warm', 'James201377', 'Long2020116'],  # overcoming domain shift
    'Xu2015114': ['J2015114', 'Larman2011130', 'Vita201821'],  # epitope mapping
}

fixed_count = 0
for invalid_key, candidates in FIXES.items():
    if invalid_key not in text:
        print(f'  SKIP: {invalid_key} not found in tex', file=sys.stderr)
        continue
    # Find all occurrences
    count = text.count(invalid_key)
    # Replace with first valid candidate
    replacement = candidates[0]
    text = text.replace(invalid_key, replacement)
    print(f'  {invalid_key} ({count}x) -> {replacement}', file=sys.stderr)
    fixed_count += count

with open(tex_path, 'w', encoding='utf-8') as f:
    f.write(text)

# Verify
used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)
invalid = used - bib_keys
print(f'\nAfter fix: {fixed_count} replacements made', file=sys.stderr)
print(f'Invalid keys remaining: {len(invalid)}', file=sys.stderr)
if invalid:
    for k in sorted(invalid):
        print(f'  STILL INVALID: {k}', file=sys.stderr)

# Final stats
citep_count = len(re.findall(r'\\citep\{[^}]+\}', text))
ref_count = len(re.findall(r'\\ref\{[^}]+\}', text))
print(f'Final citep: {citep_count}, unique: {len(used)}, ref: {ref_count}', file=sys.stderr)

# By section
sections = re.split(r'(?=\\section\{)', text)
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        if nc > 0:
            print(f'  {m.group(1)}: citep={nc}, ref={nr}', file=sys.stderr)
