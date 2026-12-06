# -*- coding: utf-8 -*-
import json, re

# Check MyImm AUROC values from all sources
main = json.load(open(r'C:/EpiPrev/results/final_main_results.json', 'r', encoding='utf-8'))
ext = json.load(open(r'C:/EpiPrev/results/final_externals.json', 'r', encoding='utf-8'))
base = json.load(open(r'C:/EpiPrev/results/baselines_full.json', 'r', encoding='utf-8'))

lines = []
lines.append('final_main_results MyImm AUROC: ' + str(main['MyImm']['AUROC']))
lines.append('final_externals MyImm ensemble AUROC: ' + str(ext['MyImm_ensemble']['AUROC']))
for x in base:
    if x.get('layer') == 'External-MyImm' and 'OURS' in x.get('model', ''):
        lines.append('baselines_full MyImm AUROC: ' + str(x['AUROC']))

# Check body text for MyImm AUROC mentions
body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()
for m in re.finditer(r'.{0,100}MyImm.{0,100}', body):
    s = m.group().replace('\n', ' ')
    if any(x in s for x in ['0.85', '0.84', '0.86']):
        lines.append('BODY: ' + s[:150])

with open(r'C:/EpiPrev/results/myimm_audit.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(lines))
print('WROTE myimm_audit.txt')
