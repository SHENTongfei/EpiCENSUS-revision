# -*- coding: utf-8 -*-
import re
# fix Pollard year in source bib (refs dir) and sync to frontiers
for p in [r'C:\EpiPrev\manuscript\refs\references.bib',
          r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib']:
    b = open(p, encoding='utf-8').read()
    m = re.search(r'@\w+\{Pollard2021vaccinology,(.*?)\n\}', b, re.DOTALL)
    if m and 'year = {2020}' in m.group(1):
        seg2 = m.group(1).replace('year = {2020}', 'year = {2021}', 1)
        b = b[:m.start()] + b[m.start():m.start()+len('@article{Pollard2021vaccinology,')] + seg2 + b[m.start()+len('@article{Pollard2021vaccinology,')+len(m.group(1)):]
        open(p, 'w', encoding='utf-8').write(b)
        print('fixed', p)
    else:
        print('skip/no-change', p)
# verify
b = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
m = re.search(r'@\w+\{Pollard2021vaccinology,(.*?)\n\}', b, re.DOTALL)
print('Pollard year now:', re.search(r'year\s*=\s*\{(\d+)\}', m.group(1)).group(1))
# also verify garbage gone in this bib
print('garbage remaining:', 'Network for Genomic' in b, 'author  = {Unknown}' in b)