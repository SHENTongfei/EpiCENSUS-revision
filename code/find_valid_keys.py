# -*- coding: utf-8 -*-
import re

with open(r'C:\EpiPrev\manuscript\refs\references.bib', 'r', encoding='utf-8') as f:
    bib = f.read()

invalid = ['Ahn2022survey', 'Beauchene2022155', 'Hastie2001150', 'Horton2012protein',
           'Kirkpatrick2017forgetting', 'Lovell2003structure', 'Ragotte2021156',
           'Richardson2002protein', 'Samaey2022154', 'Venturelli2019continual',
           'Xia2020overcoming', 'Xu2015114']

# Find valid keys for each author
out = []
for inv in invalid:
    # Extract author year from key
    parts = inv.split('2')  # split on year boundary roughly
    author = inv[:len(inv)-5] if len(inv) > 5 else inv
    # Try to find in bib
    found = []
    for m in re.finditer(r'@(\w+)\{([^,]+),', bib):
        key = m.group(2)
        # Get the entry content
        start = m.end()
        depth = 1
        i = start
        while i < len(bib) and depth > 0:
            if bib[i] == '{': depth += 1
            elif bib[i] == '}': depth -= 1
            i += 1
        entry = bib[start:i-1]
        if author.lower() in entry.lower()[:500]:  # check first 500 chars
            found.append(key)
    out.append(f'{inv}: candidates = {found[:5]}')

# Also show all bib keys containing "hastie", "xia", "ah", "xu" etc
search_terms = ['hastie', 'xia', 'ahn', 'xu', 'beauchene', 'horton', 'kirkpatrick',
                'lovell', 'ragotte', 'richardson', 'samaey', 'venturelli']
for term in search_terms:
    matches = []
    for m in re.finditer(r'@(\w+)\{([^,]+),', bib):
        key = m.group(2)
        start = m.end()
        depth = 1
        i = start
        while i < len(bib) and depth > 0:
            if bib[i] == '{': depth += 1
            elif bib[i] == '}': depth -= 1
            i += 1
        entry = bib[start:i-1].lower()
        if term in entry:
            matches.append(key)
    if matches:
        out.append(f'Search "{term}": {matches}')

with open(r'C:\EpiPrev\code\key_fix.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
