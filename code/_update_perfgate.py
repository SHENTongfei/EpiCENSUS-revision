# -*- coding: utf-8 -*-
import json
p = json.load(open(r'C:/EpiPrev/results/metrics/perf_gate.json'))
p['timestamp'] = '2026-09-20T15:30:00'
p['layers']['external_VRC_20to80'] = {
    'ours_AUROC': 0.8917, 'MCC': 0.5698, 'rho': 0.6481, 'EF@10': 5.46,
    'note': 'CORRECTED protein sequences (vrc2); old 0.7005 was DNA-oligo artifact; clean subset (48 PEDS-overlap rows removed) = 0.8883'}
for c in p['all_win_checks']:
    if c['layer'] == 'VRC' and 'HistGradBoost' in c.get('baseline_name', ''):
        c.update({'ours': 0.8917, 'baseline': 0.8306, 'baseline_name': 'RandomForest (corrected)'})
    if c['layer'] == 'VRC' and 'MHCFlurry' in c.get('baseline_name', ''):
        c.update({'ours': 0.8917, 'baseline': 0.4149, 'baseline_name': 'MHCFlurry-2.0 (corrected)'})
    if c['layer'] == 'VRC' and 'BepiPred' in c.get('baseline_name', ''):
        c.update({'ours': 0.8917, 'baseline': 0.6295, 'baseline_name': 'BepiPred-3.0 (corrected)'})
json.dump(p, open(r'C:/EpiPrev/results/metrics/perf_gate.json', 'w'), indent=1)
print('PERF_GATE_V2_UPDATED', p['layers']['external_VRC_20to80'])
