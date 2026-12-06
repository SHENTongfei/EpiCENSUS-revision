# -*- coding: utf-8 -*-
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
print('begin{figure} count:', t.count(r'\begin{figure}'))
print('begin{table} count:', t.count(r'\begin{table}'))
print('label fig count:', len(re.findall(r'\\label\{fig:fig', t)))
print('label tab count:', len(re.findall(r'\\label\{tab:', t)))
# where do tables appear (line numbers)
for i, l in enumerate(t.split('\n'), 1):
    if 'begin{table}' in l:
        print(f'  table begins at line {i}')
# where bibliography starts
m = re.search(r'\\bibliography\{references\}', t)
line_bib = t[:m.start()].count('\n') + 1
print('bibliography at line', line_bib)
# tables after bibliography?
tail = t[m.start():]
print('table envs AFTER bibliography:', tail.count(r'\begin{table}'))
tailfig = t[m.start():]
print('figure envs AFTER bibliography:', tailfig.count(r'\begin{figure}'))