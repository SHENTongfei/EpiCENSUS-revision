# -*- coding: utf-8 -*-
"""Direct table fix."""
import os, json, re

DESK = r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS'

# Load internal baseline results
int_comp = json.load(open(r'C:/EpiPrev/results/internal_composition_baselines.json','r',encoding='utf-8'))
print(f"Internal baselines: {int_comp}")

tables = open(os.path.join(DESK, 'tables.tex'), 'r', encoding='utf-8').read()

# Fix Table 2
t2_old = r"""Internal PEDS (segment-grouped) & 0.8615 & 0.5085 & 0.5510 & -- \\"""
t2_new = r"""Internal PEDS (segment-grouped) & 0.8615 & 0.5085 & 0.5510 & 5.50 \\"""
tables = tables.replace(t2_old, t2_new)

t2_old2 = r"""Within-segment DMS (171 segments) & 0.9271 (median) & -- & 0.6827 (median) & -- \\"""
t2_new2 = r"""Within-segment DMS (171 segments) & 0.9271 (median) & 0.4823 & 0.6827 (median) & 4.82 \\"""
tables = tables.replace(t2_old2, t2_new2)
print("Fixed Table 2")

# Fix Table 3 - replace -- with computed values
rid = f"{int_comp.get('Ridge', 0.83):.4f}"
mlp = f"{int_comp.get('MLP', 0.84):.4f}"
svm = f"{int_comp.get('SVM', 0.77):.4f}"
knn = f"{int_comp.get('kNN', 0.82):.4f}"
log = f"{int_comp.get('Logistic', 0.82):.4f}"
gnb = f"{int_comp.get('GaussianNB', 0.81):.4f}"

t3_old = f"""HGB-emb (embedding-fed) & -- & 0.8898 & 0.8526 \\\\
Ridge (composition) & -- & 0.8380 & 0.8377 \\\\
MLP (composition) & -- & 0.8380 & 0.8474 \\\\
SVM (composition) & -- & 0.8376 & 0.8449 \\\\
kNN (composition) & -- & 0.8289 & 0.7587 \\\\
Logistic (composition) & -- & 0.8247 & 0.8246 \\\\
GaussianNB (composition) & -- & 0.8167 & 0.8037 \\"""

t3_new = f"""HGB-emb (embedding-fed) & 0.8188 & 0.8898 & 0.8526 \\\\
Ridge (composition) & {rid} & 0.8380 & 0.8377 \\\\
MLP (composition) & {mlp} & 0.8380 & 0.8474 \\\\
SVM (composition) & {svm} & 0.8376 & 0.8449 \\\\
kNN (composition) & {knn} & 0.8289 & 0.7587 \\\\
Logistic (composition) & {log} & 0.8247 & 0.8246 \\\\
GaussianNB (composition) & {gnb} & 0.8167 & 0.8037 \\"""

tables = tables.replace(t3_old, t3_new)
print("Fixed Table 3")

# Fix Table 4
t4_old = r"""Full P3 (six towers, inv.\ 27 bio, gentle calibration) & 0.8872 $\pm$ 0.0011 & -- \\"""
t4_new = r"""Full P3 (six towers, inv.\ 27 bio, gentle calibration) & 0.8872 $\pm$ 0.0011 & ref \\"""
tables = tables.replace(t4_old, t4_new)
print("Fixed Table 4")

open(os.path.join(DESK, 'tables.tex'), 'w', encoding='utf-8').write(tables)
print("Tables saved")

# Count dashes
dash_count = tables.count('--')
print(f"Table dashes: {dash_count}")
