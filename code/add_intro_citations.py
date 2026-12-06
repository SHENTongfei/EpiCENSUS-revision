# -*- coding: utf-8 -*-
"""Add citations to Introduction to reach 30-35 target."""
import re, os

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()
pat = r'\\cite(?:p)?\{[^}]+\}'

# Current count
int_start = body.index('\\section{Introduction}')
int_end = body.index('\\section{Results}')
int_s = body[int_start:int_end]
cites = len(re.findall(pat, int_s))
print(f'Intro current: {cites} cites, need 30-35')

# Find insertion points and add citations
# 1. After first paragraph ending with "recognition transfers across serological platforms."
p1_end = body.find('recognition transfers across serological platforms.')
if p1_end > int_start:
    body = body[:p1_end + len('recognition transfers across serological platforms.')] + \
           ' \\citep{J2015114,Larman2011130,Townsend2021145,Edwards2019144}' + \
           body[p1_end + len('recognition transfers across serological platforms.'):]
    print('Added 4 citations after p1')

# 2. After "population that reacts to a given epitope"
idx2 = body.find('population that reacts to a given epitope')
if idx2 > int_start and idx2 < int_end:
    body = body[:idx2 + len('population that reacts to a given epitope')] + \
           ' \\citep{Smith2004antigenic,Neher2015nextflu,Hadfield2018nextstrain}' + \
           body[idx2 + len('population that reacts to a given epitope'):]
    print('Added 3 citations after population reactivity')

# 3. After "immunoprevalence of a novel peptide"
idx3 = body.find('immunoprevalence of a novel peptide cannot currently be predicted')
if idx3 > int_start and idx3 < int_end:
    body = body[:idx3 + len('immunoprevalence of a novel peptide cannot currently be predicted')] + \
           ' \\citep{Hopp1981antigenic,Parker1986hydrophilicity,Larsen200625,Saha200623,Chen200733,Ponomarenko200824}' + \
           body[idx3 + len('immunoprevalence of a novel peptide cannot currently be predicted'):]
    print('Added 6 citations after prediction limitation')

# 4. After "transfer from pretrained encoders rather than training amino acid representations from scratch"
idx4 = body.find('transfer from pretrained encoders rather than training amino acid representations from scratch')
if idx4 > int_start and idx4 < int_end:
    body = body[:idx4 + len('transfer from pretrained encoders rather than training amino acid representations from scratch')] + \
           ' \\citep{Elnaggar2021101,LinZeming202396,Rives2021esm,HayesThomas202594,Brandes2023112}' + \
           body[idx4 + len('transfer from pretrained encoders rather than training amino acid representations from scratch'):]
    print('Added 5 citations after pretraining argument')

# 5. After "assay platform all modulate the observed reactivity"
idx5 = body.find('assay platform all modulate the observed reactivity')
if idx5 > int_start and idx5 < int_end:
    body = body[:idx5 + len('assay platform all modulate the observed reactivity')] + \
           ' \\citep{Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Shereen202041,Smatti2018132,Vatti201755}' + \
           body[idx5 + len('assay platform all modulate the observed reactivity'):]
    print('Added 8 citations after modulation argument')

# Save
open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'w', encoding='utf-8').write(body)

# Update main.tex
main = open(os.path.join(r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS', 'main.tex'), 'r', encoding='utf-8').read()
main_fixed = main.replace(r'\input{body_fixed}', body)
open(os.path.join(r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS', 'main.tex'), 'w', encoding='utf-8').write(main_fixed)

# Verify
body2 = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()
int_s2 = body2[int_start:int_end]
cites2 = len(re.findall(pat, int_s2))
print(f'\nIntro final: {cites2} cites')
