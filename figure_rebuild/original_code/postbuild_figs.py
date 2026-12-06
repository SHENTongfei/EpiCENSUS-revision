# -*- coding: utf-8 -*-
"""Post-build: figures/ prefix + height caps on includegraphics."""
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

def fix(m):
    opts = m.group(1) or ''
    path = m.group(2)
    if 'figures/' not in path:
        path = 'figures/' + path
    if 'height=' not in opts:
        if 'placeholder' in path:
            opts = 'width=0.92\\textwidth,height=0.52\\textheight,keepaspectratio'
        else:
            opts = 'width=\\textwidth,height=0.60\\textheight,keepaspectratio'
    return '\\includegraphics[' + opts + ']{' + path + '}'

t = re.sub(r'\\includegraphics(\[[^\]]*\])?\{([^}]*\.(?:png|jpg|eps|pdf))\}', fix, t)
open(p, 'w', encoding='utf-8').write(t)
print('includegraphics fixed:', t.count('height=0.60\\textheight') + t.count('height=0.52\\textheight'))
print('all prefixed figures/:', len(re.findall(r'\{figures/', t)))