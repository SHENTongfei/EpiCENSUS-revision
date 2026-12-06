# -*- coding: utf-8 -*-
import re
bib_path = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib'
b = open(bib_path, encoding='utf-8').read()

fixes = {
    'CliffordJoakim202219': 'Nature Machine Intelligence',
    'ElnaggarAhmed202395': 'Nature Machine Intelligence',
}
for key, journal in fixes.items():
    m = re.search(r'@\w+\{' + re.escape(key) + r',', b)
    if not m:
        print(f'{key}: entry not found')
        continue
    # find the entry body end (next @ or file end)
    nxt = b.find('\n@', m.end())
    seg_end = nxt if nxt > 0 else len(b)
    seg = b[m.start():seg_end]
    # replace empty journal field with the journal, robust to spacing
    new_seg, n = re.subn(r'journal\s*=\s*\{\s*\}', 'journal   = {' + journal + '},', seg, count=1)
    if n:
        b = b[:m.start()] + new_seg + b[seg_end:]
        print(f'{key}: journal set to {journal}')
    else:
        print(f'{key}: no empty journal field found; current=', 
              re.findall(r'journal\s*=\s*\{[^}]*\}', seg)[:1])

open(bib_path, 'w', encoding='utf-8').write(b)
# verify no more empty journals
print('\nremaining empty journal fields:', len(re.findall(r'journal\s*=\s*\{\s*\}', b)))