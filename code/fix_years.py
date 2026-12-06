# -*- coding: utf-8 -*-
import re, shutil
src_bib = r'C:\EpiPrev\manuscript\refs\references.bib'
b = open(src_bib, encoding='utf-8').read()

def set_year(b, key, year):
    m = re.search(r'@\w+\{' + re.escape(key) + r',(.*?)\n\}', b, re.DOTALL)
    if not m:
        print(f'{key}: NOT FOUND'); return b
    seg = m.group(1)
    if re.search(r'year\s*=\s*\{\s*\}', seg):
        seg2 = re.sub(r'year\s*=\s*\{\s*\}', 'year = {' + year + '},', seg, count=1)
        b = b[:m.start()] + 'B' + 'FIX' + b[m.end():]
    return b

# simpler robust per-entry: rebuild just those entries' year
def fix_year(b, key, year):
    m = re.search(r'@\w+\{' + re.escape(key) + r',', b)
    if not m: print(key,'NF'); return b
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    seg2 = re.sub(r'year\s*=\s*\{\s*\}', 'year = {' + year + '},', seg, count=1)
    b = b[:m.start()] + seg2 + b[seg_end:]
    print(key, 'year set to', year)
    return b

b = fix_year(b, 'CliffordJoakim202219', '2022')
b = fix_year(b, 'ElnaggarAhmed202395', '2023')
open(src_bib, 'w', encoding='utf-8').write(b)
shutil.copy(src_bib, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib')
print('synced')

# verify years present
for k in ['CliffordJoakim202219','ElnaggarAhmed202395']:
    m = re.search(r'@\w+\{' + re.escape(k) + r',(.*?)\n\}', b, re.DOTALL)
    if m:
        y = re.search(r'year\s*=\s*\{([^}]*)\}', m.group(1))
        print(f'  {k}: year={y.group(1) if y else "??"}')