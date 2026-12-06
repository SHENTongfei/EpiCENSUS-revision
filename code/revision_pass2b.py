# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
fixes = []
def F(old, new, tag):
    global t
    if old in t:
        t = t.replace(old, new, 1); fixes.append('OK   ' + tag)
    else:
        fixes.append('MISS ' + tag)

F("The model's knowledge is biological, and the framework verifies it against experiments.",
  "The model's knowledge is biological, and the framework is consistent with experimental landscapes.",
  'M-E2 retry')
F('EpiCENSUS ranks by population-level recognition, incorporating the HLA distribution, antigen-processing efficiency, and immune-repertoire history that together determine who actually responds',
  'EpiCENSUS ranks by population-level recognition, implicitly reflecting the average HLA background and exposure history of the calibration cohort, which the model cannot observe per individual',
  'M-F2 retry')
F('extending to full-length protein arrays and bead-based multiplex assays is the natural next test.',
  'extending to full-length protein arrays and bead-based multiplex assays is the natural next test. The PEDS donors, being household members, cluster within families; no household-level adjustment was applied.',
  'M-H2 retry (in scope para)')
F('(\\textbf{F}) Composition ladder: BLM concat',
  '(\\textbf{F}) Composition ladder: biological-language-model (BLM) concat',
  'E14b retry')
open(p, 'w', encoding='utf-8').write(t)
print('\n'.join(fixes))