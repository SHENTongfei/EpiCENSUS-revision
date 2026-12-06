# -*- coding: utf-8 -*-
import re
bib_path = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib'
b = open(bib_path, encoding='utf-8').read()
# Convert Edward200576 (GP book) from @article to @book with publisher
m = re.search(r'@\w+\{Edward200576,', b)
if m:
    nxt = b.find('\n@', m.end())
    seg_end = nxt if nxt > 0 else len(b)
    seg = b[m.start():seg_end]
    # change entry type
    seg2 = seg.replace('@article{Edward200576,', '@book{Edward200576,', 1)
    # add publisher (MIT Press), replace empty journal
    seg2, n1 = re.subn(r'journal\s*=\s*\{\s*\}', 'publisher = {MIT Press},', seg2, count=1)
    b = b[:m.start()] + seg2 + b[seg_end:]
    print('converted Edward200576 to @book (MIT Press)')
open(bib_path, 'w', encoding='utf-8').write(b)
print('remaining empty journal:', len(re.findall(r'journal\s*=\s*\{\s*\}', b)))