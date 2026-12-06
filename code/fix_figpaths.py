# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
# add figures/ prefix to includegraphics that don't already have it
t = re.sub(r'\\includegraphics(\[[^\]]*\])?\{([^}]*\.(png|jpg|eps|pdf))\}',
           lambda m: '\\includegraphics' + (m.group(1) or '') + '{figures/' + m.group(2) + '}', t)
open(p, 'w', encoding='utf-8').write(t)
# count
n = len(re.findall(r'\\includegraphics[^\{]*\{figures/', t))
print('figures-prefixed includegraphics:', n)