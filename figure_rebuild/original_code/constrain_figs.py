# -*- coding: utf-8 -*-
"""Constrain figure image height so image + caption always fit one page."""
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

def constrain(m):
    opts = m.group(1) or ''
    path = m.group(2)
    # skip if already has height=
    if 'height=' in opts:
        return m.group(0)
    if 'placeholder' in path:
        return '\\includegraphics[width=0.92\\textwidth,height=0.52\\textheight,keepaspectratio]{' + path + '}'
    return '\\includegraphics[width=\\textwidth,height=0.60\\textheight,keepaspectratio]{' + path + '}'

t2 = re.sub(r'\\includegraphics(\[[^\]]*\])?\{(figures/[^}]+)\}', constrain, t)
open(p, 'w', encoding='utf-8').write(t2)
n = t2.count('height=0.60\\textheight') + t2.count('height=0.52\\textheight')
print('constrained includegraphics:', n)