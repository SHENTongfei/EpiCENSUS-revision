# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

garbled_start = 'The best classical baseline, a random forest on composition features calibrated identically, reached 0.8306;'
garbled_end = 'trailed (Figure \\ref{fig:fig4}H; Table \\ref{tab:baselines}).'
i = t.find(garbled_start)
j = t.find(garbled_end, i)
assert i >= 0 and j > i, 'span not found'
j += len(garbled_end)
clean = ('The strongest classically calibrated baselines were histogram gradient boosting on composition features '
         '(0.8614) and the Dolphyn-style random forest (0.8751); the full classical sweep (support vector machine '
         '0.8376, multilayer perceptron 0.8380, logistic regression 0.8247, k-nearest neighbors 0.8289, ridge 0.8380, '
         'Gaussian naive Bayes 0.8167) and the two named reference tools (BepiPred-3.0 0.4269, MHCFlurry-2.0 0.4149) '
         'trailed throughout (Figure \\ref{fig:fig4}H; Table \\ref{tab:baselines}).')
t = t[:i] + clean + t[j:]
open(p, 'w', encoding='utf-8').write(t)
print('garbled span replaced; old numbers gone:', '0.8306' not in t and '0.7928' not in t)
# also verify no other stale numbers
for bad in ['0.7230', '0.6501', '0.417)', '0.6295']:
    if bad in t:
        print('  STILL PRESENT:', bad)
