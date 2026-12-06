# -*- coding: utf-8 -*-
import re

# ===== Fix 1: abbreviations at first use in main.tex =====
main_path = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(main_path, encoding='utf-8').read()

# SHAP first appears in abstract: "Integrated-gradients and SHAP analyses"
# add full form
if 'SHapley' not in t:
    t = t.replace('Integrated-gradients and SHAP analyses',
                  'Integrated gradients (IG), which explain predictions by integrating model gradients, and Shapley additive explanations (SHAP) were applied',
                  1)
    print('added SHAP+IG full forms in abstract')

# Check PhIP-seq first use in Intro
i = t.find('PhIP-seq')
if i >= 0:
    ctx = t[max(0,i-80):i+30]
    if 'phage-immunoprecipitation' not in ctx.lower():
        # need to define; find the first occurrence sentence
        t = t.replace('PhIP-seq', 'phage-immunoprecipitation sequencing (PhIP-seq)', 1)
        print('added PhIP-seq full form at first use')

# ISM in Methods
if 'in silico mutagenesis' not in t:
    i = t.find('(ISM)')
    if i < 0:
        i = t.find('ISM)')
    if i >= 0:
        # find nearest preceding context
        ctx = t[max(0,i-30):i]
        t = t.replace('Grouped-lens residue removal scores (ISM)',
                      'Grouped-lens residue removal scores (in silico mutagenesis; ISM)')
        print('added ISM full form')

open(main_path, 'w', encoding='utf-8').write(t)
print('main.tex abbreviation fixes done')

# ===== Fix 2: bib journal fields =====
bib_path = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib'
b = open(bib_path, encoding='utf-8').read()

# CliffordJoakim202219 (BepiPred-3.0) -> Nature Machine Intelligence 2022
# ElnaggarAhmed202395 (Ankh) -> Nature Machine Intelligence 2023
fixes = {
    'CliffordJoakim202219': ('journal   = {}', 'journal   = {Nature Machine Intelligence},'),
    'ElnaggarAhmed202395': ('journal   = {}', 'journal   = {Nature Machine Intelligence},'),
}
for key, (old, new) in fixes.items():
    m = re.search(r'@\w+\{' + key + r',', b)
    if m:
        # find the journal = {} within this entry
        seg_end = b.find('\n}', m.end()) + 2
        seg = b[m.start():seg_end]
        if old in seg:
            seg2 = seg.replace(old, new, 1)
            b = b[:m.start()] + seg2 + b[seg_end:]
            print(f'fixed journal for {key}')
        else:
            print(f'  journal pattern not found in {key}')
# BushmanFrederic2021136 - uncertain journal; flag (leave for user)
print('BushmanFrederic2021136: journal uncertain, left for user verification')

open(bib_path, 'w', encoding='utf-8').write(b)
print('bib journal fixes done')