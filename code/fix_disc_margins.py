# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
# Discussion stale margin numbers -> Table 3 caliber
fixes = [
    ('and the wide deficits of the named baselines (0.63 versus 0.89 AUROC on VRC2; 0.34 versus 0.86 on MyImm) quantify how different the two problems are',
     'and the deficits of the named reference tools on the external cohorts (BepiPred-3.0, 0.43 versus 0.89 AUROC on VRC2; 0.34 versus 0.86 on MyImm) quantify how different the two problems are'),
    ('and the named baselines\' wide deficits (0.63 versus 0.89 AUROC on VRC2; 0.34 versus 0.86 on MyImm) quantify how different the two problems are',
     'and the named reference tools\' deficits on the external cohorts (BepiPred-3.0, 0.43 versus 0.89 AUROC on VRC2; 0.34 versus 0.86 on MyImm) quantify how different the two problems are'),
]
n = 0
for old, new in fixes:
    if old in t:
        t = t.replace(old, new, 1); n += 1
open(p, 'w', encoding='utf-8').write(t)
print('discussion margins fixed:', n)
print('remaining "0.63 versus":', '0.63 versus' in t)
print('remaining "0.8306":', '0.8306' in t)