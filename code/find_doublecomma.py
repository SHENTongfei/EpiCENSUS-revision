# -*- coding: utf-8 -*-
import re
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
for m in re.finditer(r'\}\s*,\s*,', bib):
    ctx = bib[max(0,m.start()-70):m.end()+10].replace('\n',' ')
    print('DOUBLE-COMMA:', ctx)
    # find which entry
    pre = bib[:m.start()]
    key = re.findall(r'@\w+\{([^,]+),', pre)
    print('   in entry:', key[-1] if key else '?')