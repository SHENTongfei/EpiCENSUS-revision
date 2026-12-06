# -*- coding: utf-8 -*-
import json

# Check all external MyImm and VRC2 values
out = []
for name, path in [
    ('final_main', 'C:/EpiPrev/results/final_main_results.json'),
    ('final_externals', 'C:/EpiPrev/results/final_externals.json'),
    ('baselines_full', 'C:/EpiPrev/results/baselines_full.json'),
]:
    d = json.load(open(path, 'r', encoding='utf-8'))
    if name == 'baselines_full':
        for x in d:
            if x.get('layer') in ['External-VRC', 'External-MyImm']:
                out.append('%s %s %s %.4f' % (name, x['layer'], x['model'][:40], x['AUROC']))
    else:
        for k, v in d.items():
            if isinstance(v, dict) and ('VRC' in k or 'MyImm' in k) and 'AUROC' in v:
                out.append('%s %-25s %.4f' % (name, k, v['AUROC']))

open(r'C:/EpiPrev/results/ext_vals.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('done')
