# -*- coding: utf-8 -*-
import re
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
n = bib.count('__VERIFY__')
bib = bib.replace('{__VERIFY__}', '{JournalUncertain}')
# scan for any other underscores that could break LaTeX (in title/journal fields)
open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', 'w', encoding='utf-8').write(bib)
print('fixed __VERIFY__ placeholder:', n)
# find other problematic underscores in fields
for m in re.finditer(r'(\w+)\s*=\s*\{([^}]*_[^}]*)\}', bib):
    print('  underscore field:', m.group(1), '=', m.group(2)[:40])