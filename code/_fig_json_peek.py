# -*- coding: utf-8 -*-
"""Dump structures of all figure-bound JSONs (ablations, interp, protocol)."""
import json, os

def rec(o, d=0, maxd=3):
    if d > maxd: return
    if isinstance(o, dict):
        for k, v in o.items():
            if isinstance(v, (dict, list)):
                print('  ' * d + str(k), type(v).__name__, len(v))
                rec(v, d + 1, maxd)
            else:
                print('  ' * d + str(k), '=', str(v)[:70])
    elif isinstance(o, list):
        if o and isinstance(o[0], dict):
            print('  ' * d + '[0]:'); rec(o[0], d + 1, maxd)
        else:
            print('  ' * d, str(o[:6])[:100])

R = r'C:/EpiPrev/results'
for f in ['ablation_vrc2.json', 'ablation_p3.json', 'vrc2_protocol_check.json',
          'interp/A_attribution_tower_bio.json', 'interp/B_concept_mapping.json',
          'interp/C_ism_aa_preferences.json', 'interp/D_calibration_delta.json',
          'interp/E_l1_surrogate_rules.json', 'interp/F_shap_summary.json',
          'interp/G_true_ism_650M_grouped.json', 'interp/vrc2_attribution.json',
          'interp/vrc2_shap.json', 'interp/vrc2_concept.json',
          'interp/vrc2_calibration_delta.json', 'interp/vrc2_l1_rules.json',
          'interp/hfc_recheck.json', 'internal_final_grouped.json',
          'peds_vrc_overlap_audit.json', 'metrics/perf_gate.json']:
    p = os.path.join(R, f)
    if os.path.exists(p):
        try:
            print('=' * 8, os.path.basename(f))
            rec(json.load(open(p, encoding='utf-8')))
        except Exception as e:
            print(f, 'ERR', e)
    else:
        print('MISSING', f)
