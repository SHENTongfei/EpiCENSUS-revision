# -*- coding: utf-8 -*-
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()

keys = sorted(re.findall(r'@\w+\{([^,]+),', bib))
print(f'Total keys in references.bib: {len(keys)}', file=sys.stderr)
for k in keys:
    print(k, file=sys.stderr)

# Check which keys contain specific author names
search_terms = ['tan', 'wallace', 'yosinski', 'ahn', 'kirkpatrick', 'ventura']
for term in search_terms:
    matches = [k for k in keys if term in k.lower()]
    if matches:
        print(f'  Found "{term}": {matches}', file=sys.stderr)
