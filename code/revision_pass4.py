# -*- coding: utf-8 -*-
"""Pass 4: style copy-editor findings (skip items fixed by pass3)."""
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

# S1 intro adverb
F('and VirScan-type assays measure, for tens of thousands of synthetic peptides simultaneously, the fraction',
  'and VirScan-type assays simultaneously measure, for tens of thousands of synthetic peptides, the fraction',
  'S1')

# S3 discussion wins->excels
F('It wins on the epidemiological quantity itself', 'It excels on the epidemiological quantity itself', 'S3')

# S4 conclusion tense
F('It outperformed every baseline we tested on three human cohorts', 'It outperforms every baseline we tested on three human cohorts', 'S4')

# S5 comma culminating
F('or structure accessibility (Kolaskar and Tongaonkar, 1990; Larsen et al., 2006; Saha and Raghava, 2006; Chen et al., 2007; Ponomarenko and Bourne, 2008; Kringelum et al., 2012; Sanchez-Trincado et al., 2017), culminating',
  'or structure accessibility, culminating',
  'S5 hard-coded cites removed (covered by citep)')

# S6 consequently
F('consequently the immunoprevalence of a novel peptide cannot currently be predicted by any published method.',
  'consequently, no published method can currently predict the immunoprevalence of a novel peptide.',
  'S6')

# S7 favoring
F('which makes transfer from pretrained encoders the natural choice rather than learning amino acid representations from scratch',
  'favoring transfer from pretrained encoders over learning amino acid representations from scratch',
  'S7')

# S8 modulate it
F('and assay platform all modulate the observed reactivity \\citep{Vatti201755,Briney201951};',
  'and assay platform all modulate it \\citep{Vatti201755,Briney201951};',
  'S8')

# S9 labels
F('properties of peptides without task-specific supervision \\citep{LinZeming202396',
  'properties of peptides without task-specific labels \\citep{LinZeming202396',
  'S9')

# S10 own own
F("beats a re-implementation of the source paper's own baseline under its own split logic",
  "beats a re-implementation of the source paper's baseline under its own split logic",
  'S10')

# S11 stacked relatives
F('an ESM2-3B-dominated attribution profile that is stable across six evaluation contexts, that is mechanistically disjoint from the calibration subspace, explaining simultaneously why the model transfers across cohorts and why naive pretraining alone fails',
  'an ESM2-3B-dominated attribution profile that is stable across six evaluation contexts yet mechanistically disjoint from the calibration subspace, explaining why the model transfers across cohorts and why naive pretraining alone fails',
  'S11')

# S12 experience->findings
F('against published deep mutational scanning experience in other systems',
  'against published deep mutational scanning findings in other systems',
  'S12')

# S13 while remaining
F("This consistency with experimentally characterized landscapes supports the model's rankings, while remaining a within-distribution check rather than external validation.",
  "This consistency with experimentally characterized landscapes supports the model's rankings, though the comparison remains a within-distribution check rather than external validation.",
  'S13')

# S15 identical->same
F('under the identical protocol (internal pretraining plus 20\\% calibration) as EpiCENSUS',
  'under the same protocol (internal pretraining plus 20\\% calibration) as EpiCENSUS',
  'S15')

# S16 per-tower repeat
F('Per-tower shares normalize per-tower absolute attribution mass to one;',
  "Per-tower shares normalize each tower's absolute attribution mass to one;",
  'S16')

# S17 reacts->react
F('each labeled by the fraction of the 439 samples that reacts above platform background',
  'each labeled by the fraction of the 439 samples that react above platform background',
  'S17')

# S18 splits x3
F('reaches 0.9863 AUROC under row-wise splits but 0.8250--0.8256 under segment-grouped splits',
  'reaches 0.9863 AUROC when split row-wise but 0.8250--0.8256 when grouped by segment',
  'S18')

# S22 ladder sentence
F('The transfer ladder decomposes where the gain comes from (Figure \\ref{fig:fig4}F).',
  'The transfer ladder decomposes the source of the gain (Figure \\ref{fig:fig4}F).',
  'S22')

# S23 MyImm whose
F('an infant cohort whose antigenic content and immune history differ radically from the adult viral panel',
  'an infant cohort; its antigenic content and immune history differ radically from the adult viral panel',
  'S23')

# S24 every baseline tested -> every model tested (in MyImm sentence)
F('outperforming every baseline tested, with a +0.0123 AUROC lead over the strongest classical baseline',
  'outperforming every model tested, with a +0.0123 AUROC lead over the strongest classical baseline',
  'S24')

# S25 Decile-wise drop
F('Decile-wise, observed prevalence rises monotonically from the first to the tenth predicted-score decile',
  'Observed prevalence rises monotonically from the first to the tenth predicted-score decile',
  'S25')

# S26 both both
F('matches or slightly exceeds both the no-bio model and the all-30 model on both external cohorts',
  'matches or slightly exceeds the no-bio and all-30 models on both external cohorts',
  'S26')

# S27 contexts parenthetical
F('Across six evaluation contexts, the internal benchmark, the VRC2 panel overall, its three genera separately, and MyImm, the six encoder towers contribute',
  'Across six evaluation contexts (the internal benchmark, the VRC2 panel overall, its three genera separately, and MyImm), the six encoder towers contribute',
  'S27')

# S28 top single
F('The top single dimensions by mean SHAP magnitude are concretely identifiable',
  'The top dimensions by mean SHAP magnitude are individually identifiable',
  'S28')

# S29 Restricting dangle (adapted post-F22)
F('Restricting to the 171 segments with at least 40 variants, a within-segment five-fold model---trained only on variants of the same segment---ranks held-out variants of that segment with median AUROC 0.9271',
  'Within the 171 segments with at least 40 variants, a within-segment five-fold model trained only on variants of the same segment ranks held-out variants with median AUROC 0.9271',
  'S29a')
F('Restricting to the 171 segments with at least 40 variants, a within-segment five-fold model---trained only on variants of the same segment---ranks held-out variants with median AUROC 0.9271',
  'Within the 171 segments with at least 40 variants, a within-segment five-fold model trained only on variants of the same segment ranks held-out variants with median AUROC 0.9271',
  'S29b')

# S30 run-on split
F('and we do not claim the anti-hydrophobic tilt is antigenic: simple composition alone achieves a strong but purely linear association',
  'and we do not claim the anti-hydrophobic tilt is antigenic. Simple composition alone achieves a strong but purely linear association',
  'S30')

# S31 where->whereas
F('on VRC2 and MyImm) where the BLM-channel surrogate reaches 0.94--0.95',
  'on VRC2 and MyImm) whereas the BLM-channel surrogate reaches 0.94--0.95',
  'S31')

# S32 exactly
F('through exactly the public-epitope bridge that serosurveillance applications require',
  'through the public-epitope bridge that serosurveillance applications require',
  'S32')

# S33 This agreement -> These results
F("This agreement indicates that the model tracks the same measurement distribution",
  "These results indicate that the model tracks the same measurement distribution",
  'S33')

# S34 calibration triple
F('a universal lens does not abolish cohort-specific calibration; rather, it makes calibration cheap and safe',
  'a universal lens does not abolish cohort-specific calibration but makes it cheap and safe',
  'S34')

# S35 baseline collision
F('towers supply a stable, low-variance baseline that anchors the ensemble',
  'towers supply a stable, low-variance signal that anchors the ensemble',
  'S35')

# S36 which is well matched
F('long-context dependencies \\citep{ElnaggarAhmed202395}, which is well matched to the long gut-phage protein segments',
  'long-context dependencies \\citep{ElnaggarAhmed202395}, an ability well matched to the long gut-phage protein segments',
  'S36')

# S37 directly
F('The practical value follows directly from the enrichment numbers.', 'The practical value follows from the enrichment numbers.', 'S37')

# S38 MyImm screening comma
F('and on MyImm screening the top 10\\% of peptides recovers', 'and on MyImm, screening the top 10\\% of peptides recovers', 'S38')

# S39 interpreability parallelism
F('The interpretability analysis is attribution-based and therefore identifies where the model reads rather than causal biology;',
  'The interpretability analysis is attribution-based and therefore localizes where the model reads without establishing causal biology;',
  'S39')

# Conclusion/Discussion ending differentiate
F('a practical foundation for epitope-prioritized serosurveillance and a template for extending sequence-to-cohort prediction to additional pathogens and populations.',
  'a practical foundation for epitope-prioritized serosurveillance and a blueprint for extending sequence-to-cohort prediction to additional pathogens and populations.',
  'S40 ending differentiate')

open(p, 'w', encoding='utf-8').write(t)
ok = sum(1 for x in log if x.startswith('OK'))
print(f'pass4: {ok}/{len(log)}')
for x in log:
    if x.startswith('MISS'):
        print(x)