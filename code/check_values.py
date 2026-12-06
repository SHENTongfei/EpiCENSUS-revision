# -*- coding: utf-8 -*-
import json, glob

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()
tables = open(r'C:/EpiPrev/manuscript/final_paper/tables_frontiers.tex', 'r', encoding='utf-8').read()

results = []
results.append('0.8597 in body: ' + str('0.8597' in body))
results.append('0.8478 in body: ' + str('0.8478' in body))
results.append('0.8597 in tables: ' + str('0.8597' in tables))
results.append('0.8478 in tables: ' + str('0.8478' in tables))

for line in tables.split('\n'):
    if 'EpiCENSUS' in line and '0.' in line:
        results.append('Table3 EpiCENSUS: ' + line.strip())

# Find which file has 0.8597 for MyImm
for f in glob.glob(r'C:/EpiPrev/results/*.json'):
    try:
        d = json.load(open(f, 'r', encoding='utf-8'))
        for k, v in (d.items() if isinstance(d, dict) else []):
            if isinstance(v, dict) and abs(v.get('AUROC', 0) - 0.8597220838513593) < 0.0001:
                results.append('FOUND 0.8597 in %s [%s]' % (f.split('/')[-1], k))
    except:
        pass

open(r'C:/EpiPrev/results/vcheck.txt', 'w', encoding='utf-8').write('\n'.join(results))
print('WROTE')
