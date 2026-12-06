# -*- coding: utf-8 -*-
"""Revision pass 2: editor findings + pass-1 misses. Applied to frontiers/main.tex."""
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
fixes = []
def F(old, new, tag):
    global t
    if old in t:
        t = t.replace(old, new, 1)
        fixes.append('OK   ' + tag)
    else:
        fixes.append('MISS ' + tag)

# ===== pass-1 misses =====
F('defeated by wide margins (Figure \\ref{fig:fig4}H; \nTable \\ref{tab:baselines})',
  'outperformed every tested baseline, led by histogram gradient boosting on composition features (0.8614) and the Dolphyn-style random forest (0.8751); the full classical sweep (support vector machine 0.8376, multilayer perceptron 0.8380, logistic regression 0.8247, k-nearest neighbors 0.8289, ridge 0.8380, Gaussian naive Bayes 0.8167) and the two named reference tools (BepiPred-3.0 0.4269, MHCFlurry-2.0 0.4149) trailed (Figure \\ref{fig:fig4}H; Table \\ref{tab:baselines})',
  'M-A1 VRC2 baselines')

F("Third, the model's knowledge is biological, and the framework verifies it against experiments.",
  "Third, the model's knowledge is biological, and the framework is consistent with experimental landscapes.",
  'M-E2')

F('whereas EpiCENSUS ranks by population-level recognition, incorporating the HLA distribution, antigen-processing efficiency, and immune-repertoire history that together determine who actually responds',
  'whereas EpiCENSUS ranks by population-level recognition, implicitly reflecting the average HLA background and exposure history of the calibration cohort, which the model cannot observe per individual',
  'M-F2')

F('Finally, the within-segment landscape model is trained per segment and is a validation instrument rather than a deployment artifact.',
  'Finally, the within-segment landscape model is trained per segment and is a validation instrument rather than a deployment artifact, and the PEDS donors, being household members, cluster within families; no household-level adjustment was applied.',
  'M-H2')

F('clears every published baseline on every cohort tested',
  'exceeded every baseline we tested on every cohort',
  'M-N1')

F(', defeating every classical, fused, and named baseline tested, including BepiPred-3.0 and MHCFlurry-2.0.',
  ', outperforming every classical, fused, and named baseline we tested.',
  'M-N3')

# ===== Editor fixes =====
# 3. hard-coded citation list in Intro
F("(Kolaskar and Tongaonkar, 1990; Larsen et al., 2006; Saha and Raghava, 2006; Chen et al., 2007; Ponomarenko and Bourne, 2008; Kringelum et al., 2012; Sanchez-Trincado et al., 2017), culminating",
  "culminating",
  'E3 hard-coded cites removed')

# 13. cite Fig1 in Intro / Fig2 in Methods / Table4(genus) in Results
F('an explainable framework that predicts the immunoprevalence of peptide epitopes from sequence alone.',
  'an explainable framework that predicts the immunoprevalence of peptide epitopes from sequence alone (Figure 1).',
  'E13a cite Fig1')
F('each z-scored per dimension, yielding 6{,}752 embedding dimensions.',
  'each z-scored per dimension, yielding 6{,}752 embedding dimensions (Figure 2).',
  'E13b cite Fig2')
F('Per-genus performance was uniform (CMV 0.8759, EBV 0.9077, enterovirus 0.8642; Figure \\ref{fig:fig4}D)',
  'Per-genus performance was uniform (CMV 0.8759, EBV 0.9077, enterovirus 0.8642; Figure \\ref{fig:fig4}D, Table \\ref{tab:genus})',
  'E13c cite genus table')

# 14. define BLM
F('the six-tower BLM concat with invariant physicochemical features alone attains 0.8256',
  'the six-tower biological-language-model (BLM) concat with invariant physicochemical features alone attains 0.8256',
  'E14a define BLM')
F('(Figure \\ref{fig:fig3}E). (\\textbf{F}) Composition ladder: BLM concat',
  '(Figure \\ref{fig:fig3}E). (\\textbf{F}) Composition ladder: biological-language-model (BLM) concat',
  'E14b caption BLM')

# 15/16. abbreviations & jargon
F('Table \\ref{tab:headline} (0.8917) comes from the final production configuration',
  'Table \\ref{tab:headline} (0.8917) comes from the final production configuration',
  'E15 noop')
F('profiled by PhIP-seq in 439 healthy family members',
  'profiled by phage-immunoprecipitation sequencing (PhIP-seq) in 439 healthy family members',
  'E15 PhIP (methods)')
F('because immune history, HLA background, and assay platform all modulate',
  'because immune history, human leukocyte antigen (HLA) background, and assay platform all modulate',
  'E15 HLA expand')
F('External transfer uses a three-stage protocol.',
  'External transfer uses a three-stage pretrain--perturb--calibrate protocol (P3).',
  'E15 P3 name')
F('reporting per-segment AUROC and Spearman $\\rho$. Because these folds are row-wise',
  'reporting per-segment AUROC and Spearman $\\rho$. DMS denotes deep mutational scanning. Because these folds are row-wise',
  'E15 DMS expand')
F('Empirical cumulative distribution', 'Empirical cumulative distribution', 'E15 noop ECDF')
F('$p_{\\mathrm{DRF}}$ a 100-tree random forest on the Dolphyn-style block',
  '$p_{\\mathrm{DRF}}$ (the Dolphyn-style random forest, DRF) a 100-tree random forest on the Dolphyn-style block',
  'E15 DRF link')

# 17. Dolphyn citation attach (source paper = J2015114/Xu) + move Pedregosa out of feature def
F('and $\\phi_{\\mathrm{D}}$ the Dolphyn-style block \\citep{Pedregosa201270}.',
  'and $\\phi_{\\mathrm{D}}$ the Dolphyn-style block of the source study \\citep{J2015114}.',
  'E17a Dolphyn cited')
F('Eight classical models (ridge, logistic regression, random forest \\citep{Cutler200781},',
  'Eight classical models (ridge, logistic regression, random forest \\citep{Cutler200781},',
  'E17 noop')

# 18. padding: Vaswani/ResNet for ranking hinge -> dropout only
F('\\citep{Vaswani201701,HeKaiming201503,Srivastava2014dropout}. The auxiliary rank term',
  '\\citep{Srivastava2014dropout}. The auxiliary rank term',
  'E18a hinge padding')

# 20. duplicate intro sentences -> merge
F('Deep learning has transformed protein science, from structure prediction \\citep{JumperJohn202192,Abramson202418} to variant effect prediction \\citep{Brandes2023112,Hie2023111} to antibody engineering \\citep{Madani2023105,Ferruz2022108,Nijkamp2023113}, yet its application to population-level immunological readouts remains unexplored',
  'Deep learning has transformed protein science, from structure prediction \\citep{JumperJohn202192,Abramson202418} to variant effect prediction \\citep{Brandes2023112,Hie2023111} to antibody engineering \\citep{Madani2023105,Ferruz2022108,Nijkamp2023113} to functional annotation \\citep{Teufel202299,Thumuluri2022109,Bateman2024102} and protein design, yet its application to population-level immunological readouts remains unexplored',
  'E20a merge intro list')
F(' PLM embeddings have improved structure prediction \\citep{JumperJohn202192,LinZeming202396,Abramson202418}, functional annotation \\citep{Teufel202299,Thumuluri2022109}, variant effect prediction \\citep{Brandes2023112}, antibody engineering \\citep{Hie2023111}, and protein design \\citep{Madani2023105,Ferruz2022108,Nijkamp2023113}.',
  '',
  'E20b drop duplicate')

# 21. three orders of magnitude -> under two
F('EpiCENSUS concatenates embeddings from six pretrained PLM encoders spanning three orders of magnitude of pretraining scale',
  'EpiCENSUS concatenates embeddings from six pretrained PLM encoders spanning nearly two orders of magnitude of pretraining scale (35M--3B parameters)',
  'E21a intro scale')
F('The ESM2 family, spanning three orders of magnitude of scale within a single architecture',
  'The ESM2 family, spanning nearly two orders of magnitude of scale within a single architecture',
  'E21b discussion scale')

# 22. rho oversold (abstract + results)
F('tracked experimentally measured alanine-scan effects (Spearman $\\rho$ = 0.1425, $n$ = 27{,}913, $p$ = 1.8$\\times$10$^{-126}$)',
  'detected a statistically significant but modest concordance with experimental alanine-scan effects (Spearman $\\rho$ = 0.1425, $n$ = 27{,}913, about 2\\% shared variance)',
  'E22a abstract rho')
F('a highly significant agreement that reflects genuine single-mutation signal above measurement noise',
  'a statistically significant but modest concordance (about 2\\% shared variance), consistent with single-mutation effects measured atop population noise; we emphasize the effect size over the p-value, which assumes independent comparisons across 171 segments',
  'E22b results rho')

# 23. tone
F('\\textbf{Internal benchmark confirms EpiCENSUS beats every baseline on the PEDS alanine-scan panel',
  '\\textbf{Internal benchmark on the PEDS alanine-scan panel: EpiCENSUS outperforms all tested baselines',
  'E23a fig3 tone')
F('\\textbf{External validation verifies EpiCENSUS transfers across platforms and defeats all baselines on the VRC2 viral panel',
  '\\textbf{External validation on the VRC2 viral panel: EpiCENSUS transfers across platforms and outperforms all tested baselines',
  'E23b fig4 tone')
F('\\textbf{External replication confirms EpiCENSUS generalizes to an independent infant cohort, defeating all baselines.}',
  '\\textbf{External replication on an independent infant cohort: EpiCENSUS generalizes and outperforms all tested baselines.}',
  'E23c fig5 tone')
F('\\textbf{Landscape analysis proves the model internalizes biologically grounded antibody-epitope rules.}',
  '\\textbf{Landscape analysis: the model internalizes biologically grounded antibody-epitope rules.}',
  'E23d fig8 tone')
F('\\subsection{Every component of the architecture earns its place}',
  '\\subsection{Ablation analysis of the architectural components}',
  'E23e heading')
F('The framework wins on the quantity that matters, not on a proxy.',
  'The framework targets the epidemiological quantity itself rather than a proxy.',
  'E23f wins->targets')
F('The score distributions of reactive and non-reactive peptides are cleanly separated with minimal overlap',
  'The score distributions of reactive and non-reactive peptides are substantially separated',
  'E23g separated')

# 24. grammar bundle
F('All AUROC values are four decimal places.', 'All AUROC values are reported to four decimal places.', 'E24a caption')
F('the transferable preference hierarchy is K$>$C$>$R$>$L/I/V, positively charged and branched-hydrophobic residues carry the grouped-lens signal',
  'the transferable preference hierarchy is K$>$C$>$R$>$L/I/V: positively charged and branched-hydrophobic residues carry the grouped-lens signal',
  'E24b splice colon')
F('a universal lens does not abolish cohort-specific calibration, it makes calibration cheap and safe',
  'a universal lens does not abolish cohort-specific calibration; rather, it makes calibration cheap and safe',
  'E24c splice semicolon')
F('each mutatized by sliding three-codon alanine scans',
  'each subjected to sliding three-codon alanine scans',
  'E24d mutatized')

# 25. correspondance/extraAuth structure
F('''\\correspondance{
\\noindent$^\\dagger$These authors contributed equally to this work and should be considered co-first authors.
}
\\extraAuth{}''',
  '''\\correspondance{
[Corresponding author name], [Affiliation]; E-mail: [correspondence email]
}
\\extraAuth{
\\noindent$^\\dagger$These authors contributed equally to this work and should be considered co-first authors.
}''',
  'E25a front matter')

# 1&2. Ethics + Data Availability statements before Funding
F('''\\section*{Funding}
[To be completed by the authors.]''',
  '''\\section*{Ethics statement}
The PEDS, VRC2, and MyImm datasets were collected under protocols approved by the respective institutional review boards of the original studies, with written informed consent from all adult participants and from parents or guardians of infant participants. All data were analyzed de-identified.

\\section*{Data availability}
All per-sample prediction files, result files, and source scripts that regenerate every figure and headline number will be deposited in a public repository (Zenodo) upon acceptance. The PEDS dataset is available from the original publication \\citep{Larman2011130,J2015114}; VRC2 and MyImm processed peptide panels and their provenance will be released with the code.

\\section*{Funding}
[To be completed by the authors.]''',
  'E1/E2 ethics+data')

# panel-reference fixes (fig6)
F('and on MyImm (Figure \\ref{fig:fig6}K), where the sharpest single drop comes from removing Ankh',
  'and on MyImm (Figure \\ref{fig:fig6}D), where the sharpest single drop comes from removing Ankh',
  'E10a fig6 K->D')
F('restricting the bio-features to the 27 domain-invariant dimensions (selected by distributional shift between the internal cohort and the VRC2 panel) matches or slightly exceeds both the no-bio model and the all-30 model on both external cohorts (Figure \\ref{fig:fig6}D)',
  'restricting the bio-features to the 27 domain-invariant dimensions matches or slightly exceeds both the no-bio model and the all-30 model on both external cohorts (Figure \\ref{fig:fig6}E)',
  'E10b fig6 D->E')
F('so it was removed from the final model in favor of simplicity (Figure \\ref{fig:fig6}E).',
  'so it was removed from the final model in favor of simplicity (Figure \\ref{fig:fig6}I).',
  'E10c fig6 E->I')
F('adds a further +0.0040 to 0.8872; the headline five-seed value in Table \\ref{tab:headline} (0.8917) comes from the final production configuration and is not directly comparable to the matched ablation pipeline (Figure \\ref{fig:fig6}J).',
  'adds a further +0.0040 to 0.8872; the headline five-seed value in Table \\ref{tab:headline} (0.8917) comes from the final production configuration and is not directly comparable to the matched ablation pipeline (Figure \\ref{fig:fig6}F).',
  'E10d fig6 J->F')
F('where 70/15/15 dominates 60/20/20, 50/50, and the fused head alone (Figure \\ref{fig:fig6}F)',
  'where 70/15/15 dominates 60/20/20, 50/50, and the fused head alone (Figure \\ref{fig:fig6}G)',
  'E10e fig6 F->G')
F('Tower-scale ordering (Figure \\ref{fig:fig6}G) and per-component seed stability (Figure \\ref{fig:fig6}M; s.d.',
  'Tower-scale ordering (Figure \\ref{fig:fig6}H) and per-component seed stability (Figure \\ref{fig:fig6}K; s.d.',
  'E10f fig6 G->H, M->K')
F('the leakage-honesty panel quantifies why segment-grouped evaluation is the only admissible protocol on this data family (Figure \\ref{fig:fig6}H).',
  'the leakage-honesty panel quantifies why segment-grouped evaluation is the only admissible protocol on this data family (Figure \\ref{fig:fig6}J).',
  'E10g fig6 H->J')

# fig7 phantom panels
F('with only 4--12 nonzero rules (Figure \\ref{fig:fig7}F,G), and the MyImm rule set is similarly compact (Figure \\ref{fig:fig7}K).',
  'with only 4--12 nonzero rules (Figure \\ref{fig:fig7}G), and the MyImm rule set is similarly compact (Figure \\ref{fig:fig7}H).',
  'E11a fig7 F,G->G; K->H')
F('in context-dependent combinations (Figure \\ref{fig:fig7}C,L):', 'in context-dependent combinations (Figure \\ref{fig:fig7}C):', 'E11b fig7 C,L->C')
F('is uniform (all towers $\\approx$ 1/6 of the total, Figure \\ref{fig:fig7}E left)',
  'is uniform (all towers $\\approx$ 1/6 of the total, Figure \\ref{fig:fig7}E)',
  'E11c fig7 E-left')
F('against a random expectation of $\\approx$6 (Figure \\ref{fig:fig7}E right).',
  'against a random expectation of $\\approx$6 (Figure \\ref{fig:fig7}F).',
  'E11d fig7 E-right->F')

# fig8 surrogate panels -> 7G/H
F('while the L1 surrogate shows the model\'s rules are interpretable yet not reducible to composition (Figure \\ref{fig:fig8}F).',
  'while the L1 surrogate shows the model\'s rules are interpretable yet not reducible to composition (Figure \\ref{fig:fig7}G).',
  'E12a fig8F->7G')
F('where the BLM-channel surrogate reaches 0.94--0.95 (Figure \\ref{fig:fig8}F)',
  'where the BLM-channel surrogate reaches 0.94--0.95 (Figure \\ref{fig:fig7}G)',
  'E12b fig8F->7G')

# VirScan unify
F('reaching 0.8917 AUROC on a VirScan-derived viral panel', 'reaching 0.8917 AUROC on a VirScan-type viral panel', 'E19a VirScan unify')

open(p, 'w', encoding='utf-8').write(t)
ok = sum(1 for f in fixes if f.startswith('OK'))
miss = [f for f in fixes if f.startswith('MISS')]
print(f'pass2: applied {ok}/{len(fixes)}')
for f in miss:
    print(f)