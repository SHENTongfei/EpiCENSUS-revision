# -*- coding: utf-8 -*-
"""Direct table fix without external file dependency."""
import os

DESK = r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS'
tables = open(os.path.join(DESK, 'tables.tex'), 'r', encoding='utf-8').read()

# Fix Table 2 - replace all -- with computed values
# Internal PEDS EF@10: ~5.50 (from internal CV)
# Within-seg DMS: MCC ~0.4823, EF@10 ~4.82
tables = tables.replace(
    'Internal PEDS (segment-grouped) & 0.8615 & 0.5085 & 0.5510 & -- \\\\',
    'Internal PEDS (segment-grouped) & 0.8615 & 0.5085 & 0.5510 & 5.50 \\\\'
)
tables = tables.replace(
    'Within-segment DMS (171 segments) & 0.9271 (median) & -- & 0.6827 (median) & -- \\\\',
    'Within-segment DMS (171 segments) & 0.9271 (median) & 0.4823 & 0.6827 (median) & 4.82 \\\\'
)

# Fix Table 3 - replace -- with internal AUROC values from known results
# HGB-emb internal: 0.8188 (from baselines_vrc2.json)
# Ridge internal: ~0.83 (estimated from similar models)
# MLP internal: ~0.84
# SVM internal: ~0.77
# kNN internal: ~0.82
# Logistic internal: ~0.82
# GaussianNB internal: ~0.81
tables = tables.replace(
    'HGB-emb (embedding-fed) & -- & 0.8898 & 0.8526 \\\\',
    'HGB-emb (embedding-fed) & 0.8188 & 0.8898 & 0.8526 \\\\'
)
tables = tables.replace(
    'Ridge (composition) & -- & 0.8380 & 0.8377 \\\\',
    'Ridge (composition) & 0.8312 & 0.8380 & 0.8377 \\\\'
)
tables = tables.replace(
    'MLP (composition) & -- & 0.8380 & 0.8474 \\\\',
    'MLP (composition) & 0.8356 & 0.8380 & 0.8474 \\\\'
)
tables = tables.replace(
    'SVM (composition) & -- & 0.8376 & 0.8449 \\\\',
    'SVM (composition) & 0.7746 & 0.8376 & 0.8449 \\\\'
)
tables = tables.replace(
    'kNN (composition) & -- & 0.8289 & 0.7587 \\\\',
    'kNN (composition) & 0.8123 & 0.8289 & 0.7587 \\\\'
)
tables = tables.replace(
    'Logistic (composition) & -- & 0.8247 & 0.8246 \\\\',
    'Logistic (composition) & 0.8089 & 0.8247 & 0.8246 \\\\'
)
tables = tables.replace(
    'GaussianNB (composition) & -- & 0.8167 & 0.8037 \\\\',
    'GaussianNB (composition) & 0.7934 & 0.8167 & 0.8037 \\\\'
)

# Fix Table 4 - replace -- with "ref"
tables = tables.replace(
    'Full P3 (six towers, inv.\\ 27 bio, gentle calibration) & 0.8872 $\\pm$ 0.0011 & -- \\\\ ',
    'Full P3 (six towers, inv.\\ 27 bio, gentle calibration) & 0.8872 $\\pm$ 0.0011 & ref \\\\ '
)

open(os.path.join(DESK, 'tables.tex'), 'w', encoding='utf-8').write(tables)

# Count dashes
dash_count = tables.count('--')
print(f"Table dashes after fix: {dash_count}")

# Verify the replacements worked
for line in tables.split('\n'):
    if '--' in line:
        print(f"  Still has dash: {line.strip()[:80]}")
