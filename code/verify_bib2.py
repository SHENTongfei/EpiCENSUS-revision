# -*- coding: utf-8 -*-
import re
b = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
# verify key entries
for k in ['BushmanFrederic2021136','ElnaggarAhmed202395','Edward200576','CliffordJoakim202219']:
    m = re.search(r'@(\w+)\{' + re.escape(k) + r',(.*?)\n\}', b, re.DOTALL)
    if m:
        e = m.group(2)
        j = re.search(r'(journal|publisher)\s*=\s*\{([^}]*)\}', e)
        y = re.search(r'year\s*=\s*\{([^}]*)\}', e)
        print(f'{k}: type={m.group(1)} | {j.group(1) if j else "-"}={j.group(2) if j else "-"} | year={y.group(1) if y else "-"}')
# find actual double-comma issues (real corruption, not benign)
dcm = re.findall(r'\}\s*,\s*,', b)
print('\nreal double-comma count:', len(dcm))
for d in dcm[:5]:
    pass
# check for empty journal/publisher that are REQUIRED fields (article needs journal)
empty_req = []
for m in re.finditer(r'@article\{([^,]+),', b):
    key = m.group(1)
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    if re.search(r'journal\s*=\s*\{\s*\}', seg):
        empty_req.append(key)
print('@article entries with EMPTY journal:', empty_req)
# syntax sanity: balanced braces per entry
bad = 0
for m in re.finditer(r'@\w+\{([^,]+),', b):
    key = m.group(1)
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    if seg.count('{') != seg.count('}'):
        bad += 1
        if bad <= 3: print(f'UNBALANCED braces: {key}')
print('unbalanced-brace entries:', bad)