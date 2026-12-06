# -*- coding: utf-8 -*-
import re

# Table ref key mismatches: body uses tab:1..4, table labels are tab:cohorts/headline/baselines/ablations
mapping = {
    'tab:1': 'tab:cohorts',
    'tab:2': 'tab:headline',
    'tab:3': 'tab:baselines',
    'tab:4': 'tab:ablations',
}

# Fix SOURCE body so future rebuilds inherit correct refs
src = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
s = open(src, encoding='utf-8').read()
for old, new in mapping.items():
    n = len(re.findall(r'\\ref\{' + re.escape(old) + r'\}', s))
    s = re.sub(r'\\ref\{' + re.escape(old) + r'\}', '\\\\ref{' + new + '}', s)
    print(f'source: {old} -> {new}: {n} refs fixed')
open(src, 'w', encoding='utf-8').write(s)

# Fix the BUILT main.tex
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
total = 0
for old, new in mapping.items():
    n = len(re.findall(r'\\ref\{' + re.escape(old) + r'\}', t))
    t = re.sub(r'\\ref\{' + re.escape(old) + r'\}', '\\\\ref{' + new + '}', t)
    total += n
print('built main.tex: table refs fixed:', total)

# Normalize "( Table " -> "(Table " (spacing after paren from line-broken refs)
t = re.sub(r'\(\s+Table ', '(Table ', t)
t = re.sub(r'\(\s+Figure ', '(Figure ', t)
open(p, 'w', encoding='utf-8').write(t)

# verify: no tab:1-4 refs remain, all labels match
labels = set(re.findall(r'\\label\{(tab:[^}]+)\}', t))
refs = set(re.findall(r'\\ref\{(tab:[^}]+)\}', t))
print('table labels:', sorted(labels))
print('table refs:  ', sorted(refs))
print('refs without label:', sorted(refs - labels))