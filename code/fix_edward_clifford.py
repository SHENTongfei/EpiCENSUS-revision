# -*- coding: utf-8 -*-
import re, shutil
src_bib = r'C:\EpiPrev\manuscript\refs\references.bib'
b = open(src_bib, encoding='utf-8').read()

# Fix Edward200576 -> @book properly (handle any case)
m = re.search(r'@\w+\{Edward200576,', b)
if m:
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    seg2 = re.sub(r'@\w+\{Edward200576,', '@book{Edward200576,', seg, count=1)
    # ensure publisher exists and no empty journal
    seg2 = re.sub(r'journal\s*=\s*\{[^}]*\}', 'publisher = {MIT Press},', seg2)
    b = b[:m.start()] + seg2 + b[seg_end:]
    # verify type
    mt = re.search(r'@(\w+)\{Edward200576,', b)
    print('Edward type now:', mt.group(1) if mt else '?')

# Fix CliffordJoakim202219 -> Nature Machine Intelligence 2022
m = re.search(r'@\w+\{CliffordJoakim202219,', b)
if m:
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    seg2 = re.sub(r'journal\s*=\s*\{[^}]*\}', 'journal = {Nature Machine Intelligence},', seg)
    seg2 = re.sub(r'year\s*=\s*\{\s*\}', 'year = {2022},', seg2)
    b = b[:m.start()] + seg2 + b[seg_end:]
    mt = re.search(r'@\w+\{CliffordJoakim202219,(.*?)\n\}', b, re.DOTALL)
    j = re.search(r'journal\s*=\s*\{([^}]*)\}', mt.group(1)) if mt else None
    y = re.search(r'year\s*=\s*\{([^}]*)\}', mt.group(1)) if mt else None
    print('Clifford journal:', j.group(1) if j else '?', 'year:', y.group(1) if y else '?')

open(src_bib, 'w', encoding='utf-8').write(b)
shutil.copy(src_bib, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib')
print('synced')

# final scan for empty/corrupt
import sys
empt = re.findall(r'journal\s*=\s*\{\s*\}', b)
dbl = re.findall(r'\}\s*,\s*,', b)
print('remaining empty journal fields:', len(empt))
print('remaining double commas:', len(dbl))