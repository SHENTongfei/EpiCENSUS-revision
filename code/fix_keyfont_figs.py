# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

# 1. Fix \keyFont -> \noindent\textbf (robust)
if '\\keyFont{' in t:
    t = t.replace('\\keyFont{', '\\noindent\\textbf{')
    print('fixed keyFont')

# 2. Fix figure includegraphics to use figures/ prefix
def fix_fig(m):
    cmd = m.group(0)
    return cmd
# add figures/ prefix to bare filenames in includegraphics
t = re.sub(r'\\includegraphics(\[[^\]]*\])?\{([^}]*\.(png|jpg|eps|pdf))\}',
           lambda m: '\\includegraphics' + (m.group(1) or '') + '{figures/' + m.group(2) + '}',
           t)
print('fixed figure paths (figures/ prefix)')

open(p, 'w', encoding='utf-8').write(t)
print('saved')