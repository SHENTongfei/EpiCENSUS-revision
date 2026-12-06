# -*- coding: utf-8 -*-
import re
bib_path = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib'
b = open(bib_path, encoding='utf-8').read()
n = b.count('publisher = {MIT Press},,')
b = b.replace('publisher = {MIT Press},,', 'publisher = {MIT Press},')
open(bib_path, 'w', encoding='utf-8').write(b)
print('fixed', n, 'double-comma; remaining:', len(re.findall(r'\}\s*,\s*,', b)))