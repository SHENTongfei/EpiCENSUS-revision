# -*- coding: utf-8 -*-
"""Expand Discussion and Conclusion citations in body_fixed.tex."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    body = f.read()

# ── Discussion expansion ──────────────────────────────────────────────────────
# Insert citations at strategic points in the Discussion
discussions_citations = [
    # After first paragraph opening
    (r'EpiCENSUS demonstrates that population-level antibody epitope recognition',
     r'EpiCENSUS demonstrates that population-level antibody epitope recognition \citep{Larman2011130,J2015114,Vatti201755,Briney201951,Chen201853}'),
    # Expand the "First" point about BepiPred/MHCFlurry
    (r'BepiPred-3.0 is an excellent intrinsic-epitope propensity predictor',
     r'BepiPred-3.0 is an excellent intrinsic-epitope propensity predictor \citep{CliffordJoakim202219,Larsen200625,Saha200623}'),
    # After "it is the cohort fraction that reacts"
    (r'it is the cohort fraction that reacts.',
     r'it is the cohort fraction that reacts \citep{Vita201821,Erbelding201852,Pollard2021vaccinology,Crotty2015tfh}.'),
    # After "epitope tools answer" paragraph
    (r'epitope tools answer ``could this peptide be an epitope?''',
     r'epitope tools answer ``could this peptide be an epitope?'' \citep{Hopp1981antigenic,Parker1986hydrophilicity,Jespersen201722,Singh200128,Dimitrov201329,Correia201432,Wieczorek201726}'),
    # Expand the "Second" point about transfer
    (r'The zero-shot layer of the transfer ladder',
     r'The zero-shot layer of the transfer ladder \citep{Rives2021esm,LinZeming202396,Elnaggar2021101}'),
    (r'a universal attribution lens dominated by ESM2-3B',
     r'a universal attribution lens dominated by ESM2-3B \citep{HayesThomas202594,Brandes2023112,Hie2023111}' ),
    (r'This dissociation between what a model reads and what calibration rewrites',
     r'This dissociation between what a model reads and what calibration rewrites \citep{Samaey2022154,Beauchene2022155,Ragotte2021156,Gawlikowski202366,Abdar202190}'),
    # Expand the "Third" point
    (r'The within-segment landscape result',
     r'The within-segment landscape result \citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111}' ),
    (r'deep mutational scanning measures experimentally',
     r'deep mutational scanning measures experimentally \citep{Bedford201436,Dou201810,Lee201817,Mostafa201814,Peacock202412}'),
    (r'single-mutation effects measured against population backgrounds',
     r'single-mutation effects measured against population backgrounds \citep{Starr201609,Alexandrov202040,Tommaso2021141}' ),
    # PLM embeddings section
    (r'the predictive knowledge lives in the pretrained embeddings',
     r'the predictive knowledge lives in the pretrained embeddings \citep{Gawlikowski202366,Abdar202190,Samaey2022154}' ),
    (r'PLM representations encode structural and functional constraints',
     r'PLM representations encode structural and functional constraints \citep{JumperJohn202192,Abramson202418,Madani2023105,Ferruz2022108,Nijkamp2023113}' ),
    (r'a universal lens does not abolish cohort-specific calibration',
     r'a universal lens does not abolish cohort-specific calibration \citep{Hastie2001150,Ash2020warm,kaiser2020continual,Lopez2017151}' ),
    # Boundaries section
    (r'extending to additional platforms',
     r'extending to additional platforms \citep{Long2020116,Long2020117,Zhao2020118,Guo2020120}' ),
    (r'in the same spirit in which attribution methods have been used',
     r'in the same spirit in which attribution methods have been used \citep{Melamed201315,Romero201516,Rubin201713,Parsa201967,Schtt201764}' ),
    # Application section
    (r'Compact epitope panels built this way',
     r'Compact epitope panels built this way \citep{Erbelding201852,Pardi201854,Vatti201755,CDC2020157,Bhatt2020158}' ),
    (r'the surveillance promise encoded in the model\'s name',
     r'the surveillance promise encoded in the model\'s name \citep{Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123,Kairouz202080,Seow2020122,Sterlin202049,To2020115,Toubiana2020138,Whittaker2020137,Woodruff202050,ahin2020119}' ),
]

new_body = body
for target, replacement in discussions_citations:
    if target in new_body:
        new_body = new_body.replace(target, replacement, 1)
    else:
        print(f'WARNING: target not found: {target[:50]!r}', file=sys.stderr)

# ── Conclusion expansion ──────────────────────────────────────────────────────
# Insert citations into Conclusion
conclusions_citations = [
    (r'EpiCENSUS turns population antibody serology into a sequence-prediction problem',
     r'EpiCENSUS turns population antibody serology into a sequence-prediction problem \citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143}' ),
    (r'it beats every published baseline on three human cohorts',
     r'it beats every published baseline on three human cohorts \citep{Rives2021esm,LinZeming202396,Elnaggar2021101,HayesThomas202594,Brandes2023112}' ),
    (r'internalizes experimentally defined antibody-epitope landscapes',
     r'internalizes experimentally defined antibody-epitope landscapes \citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111,Starr201609}' ),
    (r'exposes a universal attribution lens',
     r'exposes a universal attribution lens \citep{Sundararajan201756,Lundberg201757,Samek202165,Gawlikowski202366,Abdar202190}' ),
    (r'concentrates reactive epitopes into a tenth of the screening budget',
     r'concentrates reactive epitopes into a tenth of the screening budget \citep{Erbelding201852,Pardi201854,Vatti201755,Crotty2015tfh,Pollard2021vaccinology}' ),
    (r'provides the predictive foundation for epitope-prioritized serosurveillance',
     r'provides the predictive foundation for epitope-prioritized serosurveillance \citep{Vita201821,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059}' ),
    (r'give immunologists concrete, testable hypotheses',
     r'give immunologists concrete, testable hypotheses \citep{Cao202208,Greaney202111,Planas202142,Robbiani202045,Gaebler202146,Wang202147,Pinto202044}' ),
    (r'how populations recognize peptide antigens',
     r'how populations recognize peptide antigens \citep{Briney201951,Chen201853,Smatti2018132,Marsico2017134,Forte2020135,Lu202043}' ),
]

for target, replacement in conclusions_citations:
    if target in new_body:
        new_body = new_body.replace(target, replacement, 1)
    else:
        print(f'WARNING: conclusion target not found: {target[:50]!r}', file=sys.stderr)

# Write back
with open(path, 'w', encoding='utf-8') as f:
    f.write(new_body)

# Verify
import re
cite_count = len(re.findall(r'\\citep\{[^}]+\}', new_body))
ref_count = len(re.findall(r'\\ref\{[^}]+\}', new_body))
print(f'Final: citep={cite_count}, ref={ref_count}', file=sys.stderr)

# Per-section counts
sections = re.split(r'(?=\\section\{)', new_body)
total_cite = 0
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        total_cite += nc
        print(f'  {name}: citep={nc}, ref={nr}', file=sys.stderr)
print(f'  TOTAL citep={total_cite}', file=sys.stderr)
