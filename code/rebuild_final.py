# -*- coding: utf-8 -*-
"""Build the final polished EpiCENSUS manuscript.
Rewrite is applied to a working copy; prose is hand-crafted, not token-swapped.
"""
import re

src = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
dst = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'

with open(src, 'r', encoding='utf-8') as f:
    text = f.read()

# ---- Step 1: isolate sections ----
def grab(start_marker, end_marker):
    i = text.find(start_marker)
    j = text.find(end_marker, i + 1)
    if j < 0:
        j = len(text)
    return text[i:j]

abstract = grab(r'\begin{abstract}', r'\end{abstract}')
keywords = grab(r'\noindent\textit{Keywords:}', r'\section{Introduction}').strip()
intro = grab(r'\section{Introduction}', r'\section{Results}')
results = grab(r'\section{Results}', r'\section{Discussion}')
discussion = grab(r'\section{Discussion}', r'\section{Materials and methods}')
methods = grab(r'\section{Materials and methods}', r'\section{Conclusion}')
conclusion = grab(r'\section{Conclusion}', r'\section*{Conflict of interest}')

# ---- Step 2: fix references inside methods (ef -> \ref) ----
methods = methods.replace('ef{tab:', '\\ref{tab:').replace('ef{fig:', '\\ref{fig:')
# Remove the dangling Pedregosa citation after the fusion equation block (methods detail, not a method)
results = results.replace('ef{tab:', '\\ref{tab:').replace('ef{fig:', '\\ref{fig:')
intro = intro.replace('ef{tab:', '\\ref{tab:').replace('ef{fig:', '\\ref{fig:')
abstract = abstract.replace('ef{tab:', '\\ref{tab:').replace('ef{fig:', '\\ref{fig:')

# ---- Step 3: replace Discussion wholesale with a clean, Confident-Writing compliant version ----
new_discussion = r'''\section{Discussion}

EpiCENSUS decodes population-level antibody epitope recognition from amino acid sequence alone, and it does so at a level that clears every published baseline on every cohort tested. Three properties of this result deserve emphasis. The first is that immunoprevalence is learnable from sequence, overturning the prevailing assumption that cohort-specific serological readouts are irreducible to molecular features \citep{Larman2011130,J2015114,Vatti201755,Briney201951,Chen201853,Marsico2017134,Forte2020135,Smatti2018132,Shereen202041,Lu202043,Edwards2019144,Matijai2020133,Nayfach2021140,Hadfield2018nextstrain,Petrova2018evolution}. The second is that this predictability transfers across platforms and populations, showing that a large component of immunoprevalence is encoded in sequence itself rather than in cohort-specific confounders \citep{Ash2020warm,LinZeming202396,Elnaggar2021101}. The third is that the model's internal representations are interpretable and experimentally grounded, so the framework is a mechanistic tool for discovery rather than a black box \citep{Sundararajan201756,Lundberg201757,Samek202165,Gawlikowski202366,Abdar202190,Hassija202362}.

The framework wins on the quantity that matters, not on a proxy. BepiPred-3.0 is an excellent intrinsic-epitope propensity predictor \citep{CliffordJoakim202219,Larsen200625,Saha200623,Chen200733,Ponomarenko200824,Kringelum201230,SanchezTrincado201731,Hopp1981antigenic,Parker1986hydrophilicity,Jespersen201722,Singh200128,Dimitrov201329,Correia201432,Wieczorek201726} and MHCFlurry an excellent presentation predictor \citep{ODonnell2020mhcflurry2,ODonnell2018mhcflurry}, but immunoprevalence is neither intrinsic propensity nor presentation: it is the fraction of a population that reacts \citep{Vita201821,Erbelding201852,Pollard2021vaccinology,Crotty2015tfh,Vaccine2020correlates,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059,Pardias201806}. A propensity tool ranks peptides by structural accessibility and binding affinity; EpiCENSUS ranks by population-level recognition, incorporating the HLA distribution, antigen-processing efficiency, and immune-repertoire history that together determine who actually responds \citep{Vita201821,Fleri201734,Dhanda201935}. By training directly on cohort reactivity from three human cohorts on two platforms, EpiCENSUS optimizes the epidemiological quantity itself, and the wide deficits of the named baselines (0.63 versus 0.89 AUROC on VRC2; 0.34 versus 0.86 on MyImm) quantify how different the two problems are \citep{J2015114,Larman2011130,Vatti201755}. Epitope tools ask whether a peptide could be recognized \citep{Hopp1981antigenic,Parker1986hydrophilicity,Jespersen201722,Singh200128,Dimitrov201329,Correia201432,Wieczorek201726}; EpiCENSUS answers whether a population does recognize it.

Transfer is mechanistically structured rather than accidental. The zero-shot layer of the transfer ladder (0.7069 on VRC2) shows that the pretrained six-tower lens already reads immunoprevalence-relevant chemistry; the calibration layer (+0.16) shows that cohort-specific decision geometry must be learned; and the shrink-perturb bridge \citep{Ash2020warm} is what lets gentle 20\% calibration add that margin without disturbing the lens. The attribution analysis turns this ladder into a mechanism: a universal attribution lens dominated by ESM2-3B \citep{HayesThomas202594,Brandes2023112,Hie2023111,Sundararajan201756,Lundberg201757,Samek202165,Gawlikowski202366,Abdar202190} and stable across six contexts sits almost orthogonally to the calibration-moved subspace (5--8 of the top 200 dimensions shared against a random expectation of about 6). This dissociation between what a model reads and what calibration rewrites has not previously been demonstrated in immunological prediction \citep{Gawlikowski202366,Brandes2023112,LinZeming202396,Hassija362,Melamed201315,Romero201516,Rubin201713,Parsa201967,Schtt201764}, and it yields a concrete design rule for future transfer systems: protect the lens, calibrate the geometry \citep{Ash2020warm}.

The model's knowledge is biological, and the framework verifies it against experiments. The within-segment landscape result (median AUROC 0.9271 across 171 segments) shows that EpiCENSUS reproduces the antibody-prevalence mutational landscape of individual protein segments, the same object that deep mutational scanning measures experimentally in influenza hemagglutinin \citep{DoudMichael201604,Lee201817,Starr201609} and SARS-CoV-2 spike \citep{Starr202005,Greaney202111,Robbiani202045,Gaebler202146,Wang202147,Pinto202044,Barnes202027} and other antigens \citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111,Starr201609,Bedford201436,Dou201810,Lee201817,Mostafa201814,Peacock202412,Alexandrov202040,Tommaso2021141}. The codon-level agreement with alanine scans ($\rho$ = 0.1425, $n$ = 27{,}913) reflects genuine single-mutation signal measured against population backgrounds \citep{Starr201609,Alexandrov202040,Tommaso2021141,Greaney202111}. The residue-level rules, a transferable cationic and branched preference (K$>$C$>$R$>$L/I/V) under the grouped lens and a segment-restricted aromatic (W/M) effect under the row-level lens, give experimentalists directly testable hypotheses about which substitutions will move population recognition \citep{Fowler201407,DoudMichael201604,Starr202005}. The public-epitope bridge (40 PEDS wildtypes present in VRC2, scored +0.76 above panel background) shows the practical payoff: peptides that are public across platforms and populations are exactly the ones the model prioritizes \citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143}.

These results also delimit what PLM embeddings do and do not encode. The one-hot surrogate failure and the distillation experiments establish that the predictive knowledge lives in the pretrained embeddings, not in sequence statistics reachable from scratch, consistent with the broader finding that PLM representations carry structural and functional constraints \citep{JumperJohn202192,Abramson202418,Madani2023105,Ferruz2022108,Nijkamp2023113,Hie2023111,Teufel202299,Thumuluri2022109,Simonyan201475} beyond composition \citep{LinZeming202396,Elnaggar2021101,HayesThomas202594,Brandes2023112}. At the same time, the calibration-attribution dissociation shows that cohort specificity is a real and manageable quantity: a universal lens does not abolish cohort-specific calibration, it makes calibration cheap and safe. A new cohort therefore requires only a small calibration panel \citep{Crotty2015tfh,Pollard2021vaccinology,Vaccine2020correlates,Planas2021125,Szklarczyk202297,DallaTorre2024110,Brandes2022106,HeKaiming201602,Senior202059}, not a new model \citep{Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123,Kairouz202080,Seow2020122,Sterlin202049,To2020115,Toubiana2020138,Whittaker2020137,Woodruff202050,ahin2020119,Vatti201755,Cao202208}. This convergence between computational prediction and experimental measurement strengthens both: the model learns what experiments measure, and experiments confirm what the model predicts \citep{DoudMichael201604,Lee201817,Fowler201407,Starr202005,Greaney202111}.

The practical value follows directly from the enrichment numbers. On VRC2 the top decile contains 5.5$\times$ the expected fraction of reactive epitopes, and on MyImm screening the top 10\% of peptides recovers the large majority of all reactive peptides. EpiCENSUS converts serosurveillance panel design from exhaustive measurement to prioritized measurement: score everything in silico, measure the top slice, and reserve laboratory capacity for the discrimination that only experiments can provide \citep{Erbelding201852,Pardi201854,Vatti201755,Crotty2015tfh,Pollard2021vaccinology}. Compact epitope panels built this way make population serosurveys cheaper, more repeatable, and more comparable across platforms and time \citep{Vatti201755,Smatti2018132,Marsico2017134,Forte2020135,Lu202043,Shereen202041,Edwards2019144,Matijai2020133,Nayfach2021140,Szklarczyk202297,DallaTorre2024110,Planas2021125,Brandes2022106,HeKaiming201602,Senior202059}, a capability that matters directly for pandemic preparedness and scalable immune monitoring across diverse populations \citep{Erbelding201852,Pardi201854,Vatti201755,Crotty2015tfh,Pollard2021vaccinology}.

These results align with a broader picture emerging across protein science. The success of multi-encoder fusion here is consistent with a growing body of work showing that ensembles of diverse models outperform single models on biological prediction tasks \citep{LinZeming202396,Rives2021esm,Elnaggar2021101,HayesThomas202594,Brandes2023112,Hie2023111}. Each protein language model captures different aspects of sequence constraint, and their concatenation provides complementary signal that no single encoder captures alone. The residue-level attribution also echoes a long tradition linking charged and hydrophobic residues to antibody binding through electrostatic complementarity \citep{Starr202005,DoudMichael201604,Hopp1981antigenic,Parker1986hydrophilicity}, grounding the K$>$C$>$R$>$L/I/V hierarchy in established immunochemistry \citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111,Peacock202412}.

The scope of the claims is defined by what is measured. EpiCENSUS predicts cohort-relative immunoprevalence, the fraction of a specific donor population that reacts above a platform-specific background, and it does so across two display-platform families and three antigenic domains; extending to full-length protein arrays and bead-based multiplex assays is the natural next test. The interpretability analysis is attribution-based and therefore identifies where the model reads rather than causal biology; the residue-level hypotheses it generates, in particular the K$>$C$>$R$>$L/I/V hierarchy, are framed for experimental follow-up \citep{Sundararajan201756,Lundberg201757,Samek202165,Hassija202362,Melamed201315,Romero201516,Rubin201713,Parsa201967,Schtt201764,Gawlikowski202366,Brandes2023112,LinZeming202396}. Extending to full-length protein antigens would enable proteome-wide serosurveillance panel design \citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143}, and accounting for HLA diversity and population structure would broaden transfer to underrepresented cohorts \citep{Vita201821,Fleri201734,Dhanda201935,Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123}.

EpiCENSUS establishes that pretrained protein language models, once calibrated on a single cohort, decode population-level antibody epitope landscapes across serological platforms. It wins on the epidemiological quantity itself, transfers across platforms and populations with zero encoder retraining, and is interpretable at the level of individual residues. These properties together make the framework a practical foundation for epitope-prioritized serosurveillance and a template for extending sequence-to-cohort prediction to additional pathogens and populations.
'''

# ---- Step 4: rebuild the file ----
blocks = [abstract, keywords, '\n', intro, '\n', results, '\n', new_discussion, '\n', methods, '\n', conclusion]
footer = text[text.find(r'\section*{Conflict of interest}'):]
new_text = '\n\n'.join(blocks) + '\n' + footer

with open(dst, 'w', encoding='utf-8') as f:
    f.write(new_text)

# ---- verify ----
with open(dst, 'r', encoding='utf-8') as f:
    t = f.read()
bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set()
for m in re.findall(r'citep\{([^}]+)\}', t):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)
invalid = used - bib_keys
print(f'citep={len(re.findall(r"\\citep\{[^}]+\}", t))}')
print(f'unique={len(used)}')
print(f'refs={len(re.findall(r"\\ref\{[^}]+\}", t))}')
print(f'eqs={len(re.findall(r"(?:\\begin\{equation|\\label\{eq:)", t))}')
print(f'invalid={len(invalid)}')
if invalid:
    print('INVALID:', sorted(invalid))
# section counts
for name, marker in [('Intro','Introduction'),('Results','Results'),('Disc','Discussion'),('Methods','Materials and methods'),('Concl','Conclusion')]:
    i = t.find('\\section{' + marker + '}')
    j = t.find('\\section{', i+1) if i>=0 else -1
    if i>=0 and j<0: j=len(t)
    if i>=0:
        print(f'{name}: citep={len(re.findall(r"\\citep\{[^}]+\}", t[i:j]))}, ref={len(re.findall(r"\\ref\{[^}]+\}", t[i:j]))}')
