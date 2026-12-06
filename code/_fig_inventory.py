# -*- coding: utf-8 -*-
"""Inventory per-sample prediction files + locate DMS/ISM data for figures."""
import numpy as np, json, os, glob, time

def show(p):
    try:
        d = np.load(p, allow_pickle=True)
        print(os.path.basename(p), {k: (d[k].shape, str(d[k].dtype)) for k in d.files})
    except Exception as e:
        print(p, 'ERR', e)

for p in [r'results/preds/internal_final_oof.npz',
          r'results/preds/final_vrc2_preds.npz',
          r'results/preds/final_p3_preds_myimm.npz',
          r'results/preds/bp3_scores.npz',
          r'results/preds/mhcflurry_scores.npz']:
    show(p)
    print('  mtime:', time.strftime('%m-%d %H:%M', time.localtime(os.path.getmtime(p))))

print('---- json candidates (dms/seg/ism/codon/ablation/protocol) ----')
for f in sorted(glob.glob(r'results/**/*.json', recursive=True)):
    b = os.path.basename(f).lower()
    if any(k in b for k in ('dms', 'seg', 'ism', 'codon', 'ablation', 'protocol')):
        print(' ', f, time.strftime('%m-%d %H:%M', time.localtime(os.path.getmtime(f))))

print('---- small json key peek ----')
for f in [r'results/baselines_vrc2.json', r'results/baseline_dolphyn_rf.json',
          r'results/baseline_mhcflurry_vrc2.json', r'results/ablation_vrc2.json',
          r'results/vrc2_protocol_check.json', r'results/final_vrc2.json',
          r'results/internal_FINAL.json']:
    try:
        j = json.load(open(f, encoding='utf-8'))
        def keys(o, d=0):
            if d > 2: return
            if isinstance(o, dict):
                for k, v in o.items():
                    print('   ' * d + str(k), type(v).__name__, (len(v) if hasattr(v, '__len__') and not isinstance(v, str) else v) if d >= 1 else '')
                    if d < 2: keys(v, d + 1)
        print(os.path.basename(f)); keys(j)
    except Exception as e:
        print(f, 'ERR', e)
