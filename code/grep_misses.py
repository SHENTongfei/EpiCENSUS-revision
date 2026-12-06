# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

def show(pat, n=340):
    i = t.find(pat)
    if i < 0:
        print('NOT FOUND:', pat[:60]); return
    print('---', pat[:50], '---')
    print(repr(t[i:i+n])[:500])

show('defeated by wide margins')
show('verifies it against experiments')
show('incorporating the HLA')
show('validation instrument rather than a deployment artifact')
show('clears every published baseline')
show('including BepiPred-3.0 and MHCFlurry')