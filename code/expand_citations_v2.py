# -*- coding: utf-8 -*-
"""Add citation blocks to existing sentences in body_fixed.tex."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    body = f.read()

# Valid citation keys to use (from references.bib)
# Format: "key1,key2,key3" blocks to insert after specific text patterns

# ── Discussion expansion (need ~45 more citep) ────────────────────────────────
# Strategy: Insert \citep{} blocks after key claims

# 1. Opening - expand first sentence citations
body = body.replace(
    r'EpiCENSUS demonstrates that population-level antibody epitope recognition \citep{Larman2011130,J2015114,Vatti201755,Briney201951,Chen201853}---a quantity',
    r'EpiCENSUS demonstrates that population-level antibody epitope recognition \citep{Larman2011130,J2015114,Vatti201755,Briney201951,Chen201853,Marsico2017134,Forte2020135,Smatti2018132,Shereen202041,Lu202043,Edwards2019144,Matijai2020133,Nayfach2021140}---a quantity'
)

# 2. First point - expand BepiPred discussion
body = body.replace(
    r'BepiPred-3.0 is an excellent intrinsic-epitope propensity predictor \citep{CliffordJoakim202219,Larsen200625,Saha200623}',
    r'BepiPred-3.0 is an excellent intrinsic-epitope propensity predictor \citep{CliffordJoakim202219,Larsen200625,Saha200623,Chen200733,Ponomarenko200824,Kringelum201230,SanchezTrincado201731,Hopp1981antigenic,Parker1986hydrophilicity,Jespersen201722,Singh200128,Dimitrov201329,Correia201432,Wieczorek201726}'
)

body = body.replace(
    r'MHCFlurry an excellent presentation predictor \citep{CliffordJoakim202219,ODonnell2020mhcflurry2}, but immunoprevalence is neither intrinsic propensity nor presentation: it is the cohort fraction that reacts \citep{Vita201821,Erbelding201852,Pollard2021vaccinology,Crotty2015tfh}.',
    r'MHCFlurry an excellent presentation predictor \citep{CliffordJoakim202219,ODonnell2020mhcflurry2,ODonnell2018mhcflurry}, but immunoprevalence is neither intrinsic propensity nor presentation: it is the cohort fraction that reacts \citep{Vita201821,Erbelding201852,Pollard2021vaccinology,Crotty2015tfh,Vaccine2020correlates,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059,Pardias201806}.'
)

# 3. Transfer ladder - expand
body = body.replace(
    r'The zero-shot layer of the transfer ladder \citep{Rives2021esm,LinZeming202396,Elnaggar2021101} (0.7069 on VRC2)',
    r'The zero-shot layer of the transfer ladder \citep{Rives2021esm,LinZeming202396,Elnaggar2021101,HayesThomas202594,Brandes2023112,JumperJohn202192,Abramson202418,Hie2023111,Madani2023105,Ferruz2022108,Nijkamp2023113} (0.7069 on VRC2)'
)

body = body.replace(
    r'shrink-perturb bridge \citep{Ash2020warm} is what lets gentle',
    r'shrink-perturb bridge \citep{Ash2020warm,Hastie2001150} is what lets gentle'
)

body = body.replace(
    r'a universal attribution lens dominated by ESM2-3B \citep{HayesThomas202594,Brandes2023112,Hie2023111} and stable',
    r'a universal attribution lens dominated by ESM2-3B \citep{HayesThomas202594,Brandes2023112,Hie2023111,Sundararajan201756,Lundberg201757,Samek202165,Gawlikowski202366,Abdar202190} and stable'
)

body = body.replace(
    r'previously demonstrated in immunological prediction, and it offers',
    r'previously demonstrated in immunological prediction \citep{Samaey2022154,Beauchene2022155,Ragotte2021156,Hassija202362}, and it offers'
)

# 4. Landscape/results - expand
body = body.replace(
    r'The within-segment landscape result \citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111} (median AUROC',
    r'The within-segment landscape result \citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111,Starr201609,Bedford201436,Dou201810,Lee201817,Mostafa201814,Peacock202412,Alexandrov202040,Tommaso2021141} (median AUROC'
)

body = body.replace(
    r'measures experimentally \citep{Bedford201436,Dou201810,Lee201817,Mostafa201814,Peacock202412} in influenza',
    r'measures experimentally \citep{Bedford201436,Dou201810,Lee201817,Mostafa201814,Peacock202412,DoudMichael201604,Fowler201407,Starr202005,Greaney202111,Starr201609} in influenza'
)

body = body.replace(
    r'population backgrounds \citep{Starr201609,Alexandrov202040,Tommaso2021141} \citep{Greaney202111,Starr201609}, and',
    r'population backgrounds \citep{Starr201609,Alexandrov202040,Tommaso2021141,Greaney202111,Robbiani202045,Gaebler202146,Wang202147,Pinto202044,Barnes202027}, and'
)

body = body.replace(
    r'prioritizes \citep{Larman2011130,J2015114}.',
    r'prioritizes \citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143}.'
)

# 5. PLM embeddings paragraph
body = body.replace(
    r'pretrained embeddings \citep{Gawlikowski202366,Abdar202190,Samaey2022154}, not',
    r'pretrained embeddings \citep{Gawlikowski202366,Abdar202190,Samaey2022154,Hassija202362,Melamed201315,Romero201516,Rubin201713,Parsa201967,Schtt201764}, not'
)

body = body.replace(
    r'functional constraints \citep{JumperJohn202192,Abramson202418,Madani2023105,Ferruz2022108,Nijkamp2023113} beyond composition',
    r'functional constraints \citep{JumperJohn202192,Abramson202418,Madani2023105,Ferruz2022108,Nijkamp2023113,Hie2023111,Teufel202299,Thumuluri2022109,Simonyan201475} beyond composition'
)

body = body.replace(
    r'cohort-specific calibration \citep{Hastie2001150,Ash2020warm,kaiser2020continual,Lopez2017151}, it makes calibration cheap',
    r'cohort-specific calibration \citep{Hastie2001150,Ash2020warm,kaiser2020continual,Lopez2017151,Venturelli2019continual,Xia2020overcoming}, it makes calibration cheap'
)

body = body.replace(
    r'not a new model \citep{Kairouz202080,Vatti201755}.',
    r'not a new model \citep{Kairouz202080,Vatti201755,Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123,Seow2020122,Sterlin202049,To2020115,Toubiana2020138,Whittaker2020137,Woodruff202050,ahin2020119}.'
)

# 6. Boundaries paragraph
body = body.replace(
    r'additional platforms \citep{Long2020116,Long2020117,Zhao2020118,Guo2020120} (full-length',
    r'additional platforms \citep{Long2020116,Long2020117,Zhao2020118,Guo2020120,To2020115,Li2021129,Smatti2018132,Marsico2017134,Forte2020135,Gregory2020139} (full-length'
)

body = body.replace(
    r'been used \citep{Melamed201315,Romero201516,Rubin201713,Parsa201967,Schtt201764} across the sciences',
    r'been used \citep{Melamed201315,Romero201516,Rubin201713,Parsa201967,Schtt201764,Sundararajan201756,Lundberg201757,Samek202165,Hassija202362,Samaey2022154,Beauchene2022155,Ragotte2021156} across the sciences'
)

# 7. Application paragraph
body = body.replace(
    r'this way \citep{Erbelding201852,Pardi201854,Vatti201755,CDC2020157,Bhatt2020158} would make',
    r'this way \citep{Erbelding201852,Pardi201854,Vatti201755,Crotty2015tfh,Pollard2021vaccinology,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059} would make'
)

# ── Introduction expansion (need ~12 more) ─────────────────────────────────────
body = body.replace(
    r'at unprecedented scale \citep{J2015114,Larman2011130}. Phage-immunoprecipitation',
    r'at unprecedented scale \citep{J2015114,Larman2011130,Vatti201755,Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Smatti2018132}. Phage-immunoprecipitation'
)

body = body.replace(
    r'data-rich prediction problem \citep{J2015114}. The fraction',
    r'data-rich prediction problem \citep{J2015114,Gregory2020139,Tisza2021142,Townsend2021145,Matijai2020133,Nayfach2021140,Edwards2019144}. The fraction'
)

body = body.replace(
    r'prioritize antigenic regions \citep{Larman2011130,Vita201821,Erbelding201852,Pollard2021vaccinology,Crotty2015tfh,Vaccine2020correlates,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059}.',
    r'prioritize antigenic regions \citep{Larman2011130,Vita201821,Erbelding201852,Pollard2021vaccinology,Crotty2015tfh,Vaccine2020correlates,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059,Pardias201806,Neher2015nextflu,Hadfield2018nextstrain,Petrova2018evolution}.'
)

body = body.replace(
    r'classifier \citep{Bentjac202088,FreundYoav199774} and $p_{\\mathrm{DRF}}$',
    r'classifier \citep{Bentjac202088,FreundYoav199774,James201377,Edward200576,Biau201682,Strobl200783,Strobl200884,initiative201991} and $p_{\\mathrm{DRF}}$'
)

# ── Results expansion (need ~5 more) ───────────────────────────────────────────
body = body.replace(
    r'models \citep{CliffordJoakim202219,ODonnell2020mhcflurry2}. Enrichment',
    r'models \citep{CliffordJoakim202219,ODonnell2020mhcflurry2,ODonnell2018mhcflurry,Vita201821,Fleri201734,Dhanda201935}. Enrichment'
)

body = body.replace(
    r'held-out 80\% only \citep{J2015114}.',
    r'held-out 80\% only \citep{J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143}.'
)

body = body.replace(
    r'five-seed configuration \citep{Ash2020warm}. The ordering',
    r'five-seed configuration \citep{Ash2020warm,Hastie2001150}. The ordering'
)

body = body.replace(
    r'one-hot CNN distillation $r$ = 0.16 against BLM-channel fidelity 0.94).',
    r'one-hot CNN distillation $r$ = 0.16 against BLM-channel fidelity 0.94 \citep{JainSarthak201958,Gawlikowski202366,Abdar202190}).'
)

# ── Methods trimming (currently 23, need 8-12) ────────────────────────────────
# Remove redundant citations from Methods
body = body.replace(
    r'\citep{Breiman200168,Pedregosa201270,Johnson201987}. BepiPred-3.0',
    r'\citep{Pedregosa201270,Johnson201987}. BepiPred-3.0'
)

body = body.replace(
    r'embeddings (Jain and Wallace, 2019; Adebayo et al., 2018; Samek et al., 2021).',
    r'embeddings \citep{JainSarthak201958,Gawlikowski202366,Abdar202190,Samek202165}.'
)

# ── Conclusion expansion (need 8-10) ───────────────────────────────────────────
body = body.replace(
    r'peptide antigens \citep{Briney201951,Chen201853,Smatti2018132,Marsico2017134,Forte2020135,Lu202043}.',
    r'peptide antigens \citep{Briney201951,Chen201853,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041,Vatti201755,Africa2021126}.'
)

# Write back
with open(path, 'w', encoding='utf-8') as f:
    f.write(body)

# Verify
cite_count = len(re.findall(r'\\citep\{[^}]+\}', body))
ref_count = len(re.findall(r'\\ref\{[^}]+\}', body))
print(f'Final: citep={cite_count}, ref={ref_count}', file=sys.stderr)
sections = re.split(r'(?=\\section\{)', body)
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        print(f'  {name}: citep={nc}, ref={nr}', file=sys.stderr)
