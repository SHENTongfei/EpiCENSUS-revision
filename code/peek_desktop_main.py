# -*- coding: utf-8 -*-
import re
t = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\main.tex', encoding='utf-8').read()
print('len:', len(t))
print('input statements:', re.findall(r'\\input\{[^}]*\}', t))
print('has begin{document}:', 'begin{document}' in t)
print('has section{Discussion}:', '\\section{Discussion}' in t)
print('has begin{abstract}:', '\\begin{abstract}' in t)
print('has Figure captions header:', 'Figure captions' in t)
print('bibliography:', re.findall(r'\\bibliography\{[^}]*\}', t))
# find where body text begins/ends
i = t.find('\\maketitle')
j = t.find('\\end{document}')
print('maketitle at', i, 'end at', j)
# show a bit after maketitle
print('after maketitle:', repr(t[i:i+60]) if i>=0 else 'n/a')