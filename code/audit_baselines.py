# -*- coding: utf-8 -*-
"""Audit all baseline result files and print summary."""
import json, os

FILES = [
    ('baseline_mhcflurry.json', 'MHCFlurry_hfc'),
    ('baseline_mhcflurry_vrc2.json', 'MHCFlurry_vrc2'),
    ('baseline_bepipred3.json', 'BepiPred3'),
    ('baseline_dolphyn_rf.json', 'DolphynRF'),
    ('baselines_vrc2.json', 'BaselinesVRC2'),
    ('unified_baselines_v2.json', 'UnifiedV2'),
    ('final_vrc2.json', 'FinalVRC2'),
    ('final_main_results.json', 'FinalMain'),
    ('final_externals.json', 'FinalExternals'),
]

for fname, label in FILES:
    path = os.path.join(r'C:/EpiPrev/results', fname)
    if not os.path.exists(path):
        print('MISSING:', fname)
        continue
    d = json.load(open(path, 'r', encoding='utf-8'))
    print('=== %s (%s) ===' % (label, fname))
    if isinstance(d, dict):
        for k, v in d.items():
            if isinstance(v, dict):
                auc = v.get('AUROC', '?')
                mcc = v.get('MCC', '?')
                rho = v.get('rho', '?')
                tag = v.get('tag', '')
                print('  %s: AUROC=%.4f MCC=%.4f rho=%.4f  (%s)' % (k, auc, mcc, rho, tag))
            else:
                print('  %s: %s' % (k, str(v)[:80]))
    elif isinstance(d, list):
        for item in d[:5]:
            print('  ', json.dumps(item, default=str)[:120])
    print()
