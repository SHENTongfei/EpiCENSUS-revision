# -*- coding: utf-8 -*-
"""Post-revision audit fixes (findings 2-22 from the auditor)."""
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
log = []
def F(old, new, tag):
    global t
    if old in t:
        t = t.replace(old, new, 1); log.append('OK   ' + tag)
    else:
        log.append('MISS ' + tag)

# 2. bootstrap sentence soften
F('Bootstrap resampling of the held-out split places the 95\\% confidence interval of the AUROC advantage over every tested baseline above zero (Figure \\ref{fig:fig4}K).',
  'Bootstrap resampling of the held-out split quantifies the uncertainty of each AUROC advantage (Figure \\ref{fig:fig4}K).',
  'F2 bootstrap')

# 3. dangling modifier
F('with an essentially identical 0.8883 on the 39-peptide subset that overlaps PEDS wildtypes removed, confirming',
  'with an essentially identical 0.8883 when the 39 peptides that overlap PEDS wildtypes are removed, confirming',
  'F3 modifier')

# 4. MyImm strongest classical -> MLP 0.8474
F('with a +0.035 AUROC lead over the strongest classical baseline (logistic regression, 0.8246)',
  'with a +0.0123 AUROC lead over the strongest classical baseline (a multilayer perceptron on composition features, 0.8474)',
  'F4 MyImm strongest')

# 5. +0.16 -> +0.18
F('the calibration layer (+0.16) shows', 'the calibration layer (+0.18) shows', 'F5 calibration +0.18')

# 6. Fig5J -> I
F('against a mean cohort prevalence of 0.63 (Figure \\ref{fig:fig5}J)',
  'against a mean cohort prevalence of 0.63 (Figure \\ref{fig:fig5}I)',
  'F6 fig5 J->I')

# 7. Fig7H -> G (MyImm rule counts)
F('and the MyImm rule set is similarly compact (Figure \\ref{fig:fig7}H).',
  'and the MyImm rule set is similarly compact (Figure \\ref{fig:fig7}G).',
  'F7 fig7 H->G')

# 8. Methods verbless sentence
F('''z-scored per dimension, yielding 6{,}752 embedding dimensions (Figure 2). To these we append a 27-dimensional domain-invariant physicochemical block (amino acid frequencies, five group frequencies, length, charge fractions, hydrophobic and aromatic fractions) selected from a 30-dimensional candidate block by ranking features on their standardized shift between internal and VRC2 marginal distributions (no labels used) and keeping the 27 lowest-shift features; the all-30 ablation in Table \\ref{tab:ablations} bounds any selection effect, and a 580-dimensional Dolphyn-style handcrafted block (4 scores, 20 amino acid frequencies, 11 DIAMOND-reduced frequencies, 400 dipeptides, 121 DIAMOND-dipeptides) z-scored per dimension.''',
  '''z-scored per dimension, yielding 6{,}752 embedding dimensions (Figure \\ref{fig:fig2}). To these we append a 27-dimensional domain-invariant physicochemical block (amino acid frequencies, five group frequencies, length, charge fractions, hydrophobic and aromatic fractions), selected from a 30-dimensional candidate block by ranking features on their standardized shift between internal and VRC2 marginal distributions (no labels used) and keeping the 27 lowest-shift features (the all-30 ablation in Table \\ref{tab:ablations} bounds any selection effect), and a 580-dimensional Dolphyn-style handcrafted block (4 scores, 20 amino acid frequencies, 11 DIAMOND-reduced frequencies, 400 dipeptides, 121 DIAMOND-dipeptides), z-scored per dimension.''',
  'F8 methods sentence')

# 9. clause splice §3.1
F('which EpiCENSUS exceeds by +0.032 AUROC; this is our re-implementation of the source paper\'s baseline under grouped cross-validation, not its originally published figure with concurrent gains in MCC (+0.075) and rank correlation (+0.041) (Table \\ref{tab:baselines}).',
  'which EpiCENSUS exceeds by +0.032 AUROC, with concurrent gains in MCC (+0.075) and rank correlation (+0.041); this is our re-implementation of the source paper\'s baseline under grouped cross-validation, not its originally published figure (Table \\ref{tab:baselines}).',
  'F9 splice')

# 10. published baseline wording (abstract + intro)
F('exceeding the source paper\'s own published baseline (0.8295) under identical segment-grouped cross-validation',
  'exceeding our re-implementation of the source paper\'s baseline (0.8295) under identical segment-grouped cross-validation',
  'F10a abstract')
F('beats the source paper\'s own published baseline under its own split logic',
  'beats a re-implementation of the source paper\'s own baseline under its own split logic',
  'F10b intro')

# 11. move orphaned sentence to end of landscape paragraph
orphan = 'This agreement indicates that the model tracks the same measurement distribution that experiments sample; because the landscape analysis reuses PEDS measurements, we treat it as a consistency check rather than independent validation \\citep{DoudMichael201604,Lee201817,Fowler201407,Starr202005,Greaney202111}.'
if orphan in t:
    t = t.replace(' ' + orphan, '', 1).replace(orphan, '', 1)
    anchor = 'exactly the ones the model prioritizes \\citep{Larman2011130,J2015114,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143}.'
    t = t.replace(anchor, anchor + '\n\n' + orphan, 1)
    log.append('OK   F11 orphan moved')
else:
    log.append('MISS F11 orphan')

# 12. delete near-duplicate ensemble sentence
F(' The success of multi-encoder fusion here is consistent with a growing body of work showing that ensembles of diverse models outperform single models on biological prediction tasks \\citep{LinZeming202396,Rives2021esm,Elnaggar2021101,HayesThomas202594,Brandes2023112,Hie2023111}.',
  '',
  'F12 dedup ensemble')

# 13. Table 3 caption double period
F('All AUROC values are reported to four decimal places..}', 'All AUROC values are reported to four decimal places.}', 'F13 caption')

# 14. repeated that-is
F('attribution profile that is stable across six evaluation contexts, that is mechanistically disjoint from the calibration subspace, explaining',
  'attribution profile that is stable across six evaluation contexts and mechanistically disjoint from the calibration subspace, explaining',
  'F14 that-is')

# 15. tense
F('and it does so at a level that exceeded every baseline we tested on every cohort',
  'and it does so at a level that exceeds every baseline we tested on every cohort',
  'F15 tense')

# 17. section ref
F('(section 3.4)', '(Section~3.4)', 'F17 section ref')

# 18. hard-coded figure numbers
F('peptide epitopes from sequence alone (Figure 1).', 'peptide epitopes from sequence alone (Figure \\ref{fig:fig1}).', 'F18a fig1 ref')
F('yielding 6{,}752 embedding dimensions (Figure 2).', 'yielding 6{,}752 embedding dimensions (Figure \\ref{fig:fig2}).', 'F18b fig2 ref')

# 19. dedup extending-to-full-length
F('extending to full-length protein arrays and bead-based multiplex assays is the natural next test.',
  'extending to bead-based multiplex assays is the natural next test.',
  'F19 dedup extending')

# 20. move eq:overlap paragraph from §2.4 to §2.8
m = re.search(r'The calibration subspace dimensionality is quantified.*?no detectable alignment between the two dimension sets\.\n*', t, re.DOTALL)
if m:
    para = m.group(0)
    t = t.replace(para, '', 1)
    anchor = 'with $\\mathbf{x}\'$ the zero baseline and 64 integration steps.'
    t = t.replace(anchor, anchor + '\n\n' + para.strip() + '\n', 1)
    log.append('OK   F20 overlap para moved')
else:
    log.append('MISS F20')

# 21. missing article
F('simple composition alone achieves strong but purely linear association', 'simple composition alone achieves a strong but purely linear association', 'F21 article')

# 22. 0.8314 into Results
F('ranks held-out variants of that segment with median AUROC 0.9271 (IQR 0.84--0.97; Figure \\ref{fig:fig8}A)',
  'ranks held-out variants of that segment with median AUROC 0.9271 (IQR 0.84--0.97; Figure \\ref{fig:fig8}A); by comparison, the grouped-trained global model scores held-out mutations at 0.8314 by in-silico mutagenesis (Methods)',
  'F22 0.8314 in Results')

open(p, 'w', encoding='utf-8').write(t)
ok = sum(1 for x in log if x.startswith('OK'))
print(f'pass3: {ok}/{len(log)}')
for x in log:
    if x.startswith('MISS'):
        print(x)