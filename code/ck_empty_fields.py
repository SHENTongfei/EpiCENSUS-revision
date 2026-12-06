# -*- coding: utf-8 -*-
import re
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
# find the 5 'corrupted' patterns with context to judge if benign
for m in re.finditer(r'=\s*\{\s*\}\s*,', bib):
    ctx = bib[max(0,m.start()-40):m.end()+5]
    print('EMPTY-FIELD context:', ctx.replace('\n',' ')[-70:])
print('\n--- dangling double comma? ---')
dcm = re.findall(r'\}\s*,\s*,', bib)
print('double-commas:', len(dcm))