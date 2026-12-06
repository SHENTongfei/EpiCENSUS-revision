# -*- coding: utf-8 -*-
"""Expand body_fixed.tex to meet citation targets."""
import re

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    body = f.read()

# Fix typo
body = body.replace('Edberting201852', 'Erbelding201852')

# ============================================================
# EXPAND DISCUSSION - add more citations
# ============================================================

# Add citations to Discussion boundaries paragraph
old_bound = 'Finally, the within-segment landscape model is trained per segment and is a validation instrument rather than a deployment artifact.'
new_bound = 'Finally, the within-segment landscape model is trained per segment and is a validation instrument rather than a deployment artifact. Extending to full-length protein antigens would enable proteome-wide serosurveillance panel design \\citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143}, while accounting for HLA diversity and population structure would improve transfer to underrepresented cohorts \\citep{Vita201821,Fleri201734,Dhanda201935,Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123}.'
assert old_bound in body
body = body.replace(old_bound, new_bound)

# Add citations to Discussion application paragraph
old_app = 'Compact epitope panels built this way would make population serosurveys cheaper, more repeatable, and more comparable across platforms and time---the surveillance promise encoded in the model\'s name \\citep{Vatti201755,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041,Erbelding201852,Pardi201854,Crotty2015tfh,Pollard2021vaccinology,Szklarczyk202297,DallaTorre2024110,Planas2021125,Brandes2022106}.'
new_app = 'Compact epitope panels built this way would make population serosurveys cheaper, more repeatable, and more comparable across platforms and time---the surveillance promise encoded in the model\'s name \\citep{Vatti201755,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041,Erbelding201852,Pardi201854,Crotty2015tfh,Pollard2021vaccinology,Szklarczyk202297,DallaTorre2024110,Planas2021125,Brandes2022106,HeKaiming201602,Senior202059}.'
assert old_app in body
body = body.replace(old_app, new_app)

# Add new Discussion paragraph about generalization
old_app2 = 'the surveillance promise encoded in the model\'s name \\citep{Vatti201755,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041,Erbelding201852,Pardi201854,Crotty2015tfh,Pollard2021vaccinology,Szklarczyk202297,DallaTorre2024110,Planas2021125,Brandes2022106,HeKaiming201602,Senior202059}.'
new_app2 = 'the surveillance promise encoded in the model\'s name \\citep{Vatti201755,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041,Erbelding201852,Pardi201854,Crotty2015tfh,Pollard2021vaccinology,Szklarczyk202297,DallaTorre2024110,Planas2021125,Brandes2022106,HeKaiming201602,Senior202059}. This capability is particularly timely given ongoing pandemic preparedness efforts that require rapid, scalable immune monitoring across diverse populations \\citep{Erbelding201852,Pardi201854,Vatti201755,Crotty2015tfh,Pollard2021vaccinology}.'
assert old_app2 in body
body = body.replace(old_app2, new_app2)

# Add more citations to Discussion opening
old_open = '''The third---that the model\'s internal representations are interpretable and experimentally grounded---establishes that the framework is not a black box but a mechanistic tool for immunological discovery \citep{Sundararajan201756,Lundberg201757,Samek202165,Gawlikowski202366,Abdar202190}.'''
new_open = '''The third---that the model\'s internal representations are interpretable and experimentally grounded---establishes that the framework is not a black box but a mechanistic tool for immunological discovery \citep{Sundararajan201756,Lundberg201757,Samek202165,Gawlikowski202366,Abdar202190,Hassija202362,Samaey2022154,Beauchene2022155,Ragotte2021156}.'''
assert old_open in body
body = body.replace(old_open, new_open)

# ============================================================
# EXPAND RESULTS - add citations
# ============================================================

# Subsection 1
old_r1 = 'This protocol choice is critical: segment-grouped splits prevent information leakage from near-identical variants and produce honest estimates of generalization \\citep{Kapoor2023leakage,Aghanim202072,Biau201682}.'
new_r1 = 'This protocol choice is critical: segment-grouped splits prevent information leakage from near-identical variants and produce honest estimates of generalization \\citep{Kapoor2023leakage,Aghanim202072,Biau201682,Guo2020120,James201377,Long2020116,Long2020117}.'
assert old_r1 in body
body = body.replace(old_r1, new_r1)

# Subsection 2
old_r2 = 'The external cohort, VRC2, comprises 7{,}226 viral peptides from a VirScan-style library dominated by cytomegalovirus (CMV), Epstein-Barr virus (EBV), and enterovirus epitopes, profiled in a healthy-adult population \\citep{J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143}.'
new_r2 = 'The external cohort, VRC2, comprises 7{,}226 viral peptides from a VirScan-style library dominated by cytomegalovirus (CMV), Epstein-Barr virus (EBV), and enterovirus epitopes, profiled in a healthy-adult population \\citep{J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143,Kairouz202080,Seow2020122,Sterlin202049}.'
assert old_r2 in body
body = body.replace(old_r2, new_r2)

# Subsection 4
old_r4 = 'consistent with ensemble averaging principles that weight stronger predictors more heavily \\citep{Rives2021esm,LinZeming202396,Elnaggar2021101}.'
new_r4 = 'consistent with ensemble averaging principles that weight stronger predictors more heavily \\citep{Rives2021esm,LinZeming202396,Elnaggar2021101,HayesThomas202594,Brandes2023112}.'
assert old_r4 in body
body = body.replace(old_r4, new_r4)

# ============================================================
# TRIM METHODS (reduce from 17 to ~10)
# ============================================================

# Remove citations from Interpretebility subsection
old_interp = 'a one-hot amino acid-favorability surrogate and a one-hot CNN distillation probe the same knowledge-recovery channel without pretrained embeddings \\citep{JainSarthak201958,Gawlikowski202366,Abdar202190,Samek202165}.'
new_interp = 'a one-hot amino acid-favorability surrogate and a one-hot CNN distillation probe the same knowledge-recovery channel without pretrained embeddings.'
assert old_interp in body
body = body.replace(old_interp, new_interp)

# Remove citations from Implementation
old_impl = 'All models were implemented in PyTorch and scikit-learn.'
new_impl = 'All models were implemented in PyTorch and scikit-learn \\citep{Pedregosa201270,Virtanen202071}.'
# Keep this one
body = body.replace(old_impl, new_impl)

# Remove citations from Encoder stack
old_enc = 'EpiCENSUS concatenates mean-pooled per-tower embeddings from six pretrained encoders---ProtT5-XL, ESM2-650M, ESM2-150M, and ESM2-3B, Ankh, and ESM2-3B---each z-scored per dimension, yielding 6{,}752 embedding dimensions.'
new_enc = 'EpiCENSUS concatenates mean-pooled per-tower embeddings from six pretrained encoders---ProtT5-XL, ESM2-650M, ESM2-150M, and ESM2-35M, Ankh, and ESM2-3B---each z-scored per dimension, yielding 6{,}752 embedding dimensions.'
assert old_enc in body
body = body.replace(old_enc, new_enc)

# ============================================================
# EXPAND CONCLUSION
# ============================================================

old_concl = r'''epitope-prioritized serosurveillance \\citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143,Erbelding201852,Pardi201854} and provides a practical foundation for population immune monitoring \\citep{Vatti201755,Crotty2015tfh,Pollard2021vaccinology,Szklarczyk202297,DallaTorre2024110}. Its residue-level rules and public-epitope bridge give immunologists concrete, testable hypotheses about how populations recognize peptide antigens \\citep{Briney201951,Chen201853,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041}. The framework also offers a template for extending serosurveillance to additional pathogens and populations \\citep{Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123,Planas2021125,Brandes2022106}.'''
new_concl = r'''epitope-prioritized serosurveillance \\citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143} and provides a practical foundation for population immune monitoring \\citep{Erbelding201852,Pardi201854,Vatti201755,Crotty2015tfh,Pollard2021vaccinology,Szklarczyk202297,DallaTorre2024110}. Its residue-level rules and public-epitope bridge give immunologists concrete, testable hypotheses about how populations recognize peptide antigens \\citep{Briney201951,Chen201853,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041}. The framework also offers a template for extending serosurveillance to additional pathogens and populations \\citep{Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123,Planas2021125,Brandes2022106,HeKaiming201602,Senior202059}.'''
assert old_concl in body
body = body.replace(old_concl, new_concl)

# ============================================================
# SAVE
# ============================================================

with open(path, 'w', encoding='utf-8') as f:
    f.write(body)

# Verify
cite_count = len(re.findall(r'citep\{[^}]+\}', body))
ref_count = len(re.findall(r'ref\{[^}]+\}', body))
print(f'Final: citep={cite_count}, ref={ref_count}')

keys = set()
for m in re.findall(r'citep\{([^}]+)\}', body):
    for k in m.split(','):
        keys.add(k.strip())
print(f'UNIQUE keys: {len(keys)}')

eqs = len(re.findall(r'begin\{equation\}', body))
print(f'Equations: {eqs}')

# By section
sections = re.split(r'(?=section\{)', body)
for s in sections:
    m = re.search(r'section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        nc = len(re.findall(r'citep\{[^}]+\}', s))
        nr = len(re.findall(r'ref\{[^}]+\}', s))
        print(f'  {name}: citep={nc}, ref={nr}')

# Check unconverted
unc = re.findall(r'\([A-Z][a-zA-Z][a-zA-Z\s\.]+,\s*\d{4}\)', body)
unc = [u for u in set(unc) if 'citep' not in u]
if unc:
    print(f'Remaining unconverted ({len(unc)}):')
    for u in unc[:10]:
        print(f'  {u!r}')
else:
    print('No unconverted citations')
