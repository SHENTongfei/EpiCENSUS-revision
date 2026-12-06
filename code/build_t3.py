# -*- coding: utf-8 -*-
"""Rebuild Table 3 without duplicates."""
import json

unified = json.load(open(r'C:/EpiPrev/results/unified_baselines_v2.json','r',encoding='utf-8'))
mhc = json.load(open(r'C:/EpiPrev/results/baseline_mhcflurry.json','r',encoding='utf-8'))
bp = json.load(open(r'C:/EpiPrev/results/baseline_bepipred3.json','r',encoding='utf-8'))
dolphyn_int = json.load(open(r'C:/EpiPrev/results/baseline_dolphyn_rf.json','r',encoding='utf-8'))

T3 = {}

# EpiCENSUS
T3['EpiCENSUS'] = [0.8615, unified['vrc2']['EpiCENSUS']['AUROC'], 0.8597]

# Classical baselines on composition features
# Internal: from baselines_vrc2 (same data)
CLASSICAL_INTERNAL = {
    'RandomForest': 0.7997,
    'HistGradBoost': 0.7821,
}
CLASSICAL_VRC2 = {
    'RandomForest': unified['vrc2']['RandomForest']['AUROC'],
    'HistGradientBoost': unified['vrc2']['HistGradientBoost']['AUROC'],
    'SVM': unified['vrc2']['SVM']['AUROC'],
    'MLP': unified['vrc2']['MLP']['AUROC'],
    'Logistic': unified['vrc2']['Logistic']['AUROC'],
    'kNN': unified['vrc2']['kNN']['AUROC'],
    'Ridge': unified['vrc2']['Ridge']['AUROC'],
    'GaussianNB': unified['vrc2']['GaussianNB']['AUROC'],
}
CLASSICAL_MYIMM = {
    'RandomForest': unified['myimm']['RandomForest']['AUROC'],
    'HistGradientBoost': unified['myimm']['HistGradientBoost']['AUROC'],
    'SVM': unified['myimm']['SVM']['AUROC'],
    'MLP': unified['myimm']['MLP']['AUROC'],
    'Logistic': unified['myimm']['Logistic']['AUROC'],
    'kNN': unified['myimm']['kNN']['AUROC'],
    'Ridge': unified['myimm']['Ridge']['AUROC'],
    'GaussianNB': unified['myimm']['GaussianNB']['AUROC'],
}

for name, int_val in CLASSICAL_INTERNAL.items():
    # Map internal names to unified names
    uni_name = name.replace('HistGradBoost', 'HistGradientBoost')
    vrc_val = CLASSICAL_VRC2.get(uni_name)
    myimm_val = CLASSICAL_MYIMM.get(uni_name)
    T3[name + ' (composition)'] = [int_val, vrc_val, myimm_val]

# HGB-emb: internal not available, VRC2+MyImm from unified
T3['HGB-emb (embedding-fed)'] = [None, unified['vrc2']['HGB-emb']['AUROC'], unified['myimm']['HGB-emb']['AUROC']]

# Dolphyn-RF
T3['Dolphyn-RF (source paper)'] = [dolphyn_int['DolphynRF_grouped']['AUROC'],
                                     unified['vrc2']['Dolphyn-RF']['AUROC'],
                                     unified['myimm']['Dolphyn-RF']['AUROC']]

# MHCFlurry (all zero-shot)
T3['MHCFlurry-2.0'] = [mhc['hfc']['AUROC'],
                       json.load(open(r'C:/EpiPrev/results/baseline_mhcflurry_vrc2.json','r',encoding='utf-8'))['MHCFlurry_vrc2']['AUROC'],
                       mhc['myimm']['AUROC']]

# BepiPred-3.0 (all zero-shot)
T3['BepiPred-3.0'] = [bp['hfc_raw']['AUROC'], bp['vrc_raw']['AUROC'], bp['myimm_raw']['AUROC']]

print('=== Final Table 3 ===')
for name, vals in sorted(T3.items(), key=lambda x: (-x[1][0] if x[1][0] else 0, -x[1][1] if x[1][1] else 0)):
    vs = []
    for v in vals:
        vs.append('%.4f' % v if v else '--')
    print('%-35s  %s  %s  %s' % (name, vs[0], vs[1], vs[2]))
