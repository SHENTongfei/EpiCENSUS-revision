# -*- coding: utf-8 -*-
"""Coherent revision pass applying adversarial-review fixes to frontiers/main.tex.
Text-only fixes: harmonize numbers to tables, soften overclaims, fix citations, disclosures."""
import re

p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()
fixes = []

def F(old, new, tag):
    global t
    if old in t:
        t = t.replace(old, new, 1)
        fixes.append('OK  ' + tag)
    else:
        fixes.append('MISS ' + tag)

# ===== A. External baseline prose -> harmonize to Table 3 (real rerun numbers) =====
F(r'''The best classical baseline, a random forest on composition features calibrated identically, reached 0.8306; the full classical sweep (support vector machine 0.7928, HistGradientBoosting 0.7858, multilayer perceptron 0.7829, logistic regression 0.7523, k-nearest neighbors 0.7521, ridge 0.7475, Gaussian naive Bayes 0.7130) and the two named baselines (BepiPred-3.0 0.6295, MHCFlurry 0.4149) were all defeated by wide margins (\ref{fig:fig4}H;''',
   r'''The strongest classical baselines calibrated identically were histogram gradient boosting on composition features (0.8614) and the Dolphyn-style random forest (0.8751); the full classical sweep (support vector machine 0.8376, multilayer perceptron 0.8380, logistic regression 0.8247, k-nearest neighbors 0.8289, ridge 0.8380, Gaussian naive Bayes 0.8167) and the two named reference tools (BepiPred-3.0 0.4269, MHCFlurry 0.4149) were all outperformed (Figure \ref{fig:fig4}H;''',
   'A1 VRC2 baselines -> Table 3')

F(r'''EpiCENSUS reached 0.8597 AUROC (MCC 0.4712, $\rho$ = 0.7565, EF@10 3.66), defeating the strongest classical baseline (random forest, 0.7230) by +0.137 AUROC and all remaining baselines by wider margins (HistGradientBoosting 0.6501, MHCFlurry 0.579, logistic regression 0.417, BepiPred-3.0 0.344) (Figure \ref{fig:fig5}A,D;''',
   r'''EpiCENSUS reached 0.8597 AUROC (MCC 0.4712, $\rho$ = 0.7565, EF@10 3.66), outperforming every baseline tested, with a +0.035 AUROC lead over the strongest classical baseline (logistic regression, 0.8246) and wider leads over the remaining sweep (random forest 0.8078, HistGradientBoosting 0.8067, MHCFlurry 0.5792, BepiPred-3.0 0.3440) (Figure \ref{fig:fig5}A,D;''',
   'A2 MyImm baselines -> Table 3')

# VRC2 honest margin sentence: add HGB-emb disclosure after the baseline sweep paragraph
F(r'''Bootstrap resampling of the held-out split places the 95\% confidence interval of the AUROC advantage over every baseline strictly above zero (Figure \ref{fig:fig4}K).''',
   r'''The strongest single-model competitor is an embedding-fed histogram gradient boosting baseline (0.8898 VRC2, 0.8526 MyImm; Table \ref{tab:baselines}); the six-tower ensemble leads it by +0.0019 and +0.0071 AUROC respectively, margins comparable to seed variability, so we position the ensemble's principal advantages as its stable tower-resolved attribution lens and cross-cohort robustness rather than raw accuracy. Bootstrap resampling of the held-out split places the 95\% confidence interval of the AUROC advantage over every tested baseline above zero (Figure \ref{fig:fig4}K).''',
   'A3 honest HGB-emb margin disclosure')

# ===== B. Transfer ladder harmonize to ablation table =====
F(r'''Naive continued pretraining without the shrink-perturb bridge yields 0.8673, scratch training on the 20\% calibration slice yields 0.8838, and the complete P3 protocol (pretrain, shrink-perturb with $\lambda$ = 0.7 and $\sigma$ = 0.05, then gentle 20\% calibration) yields 0.8918 in the five-seed configuration \citep{Ash2020warm}. The ordering establishes two points: calibration data are indispensable (+0.16 over zero-shot), and the shrink-perturb bridge protects the pretrained lens during calibration (+0.017 over scratch).''',
   r'''Naive continued pretraining without the shrink-perturb bridge yields 0.8654, scratch training on the 20\% calibration slice yields 0.8832, and the complete P3 protocol (pretrain, shrink-perturb with $\lambda$ = 0.7 and $\sigma$ = 0.05, then gentle 20\% calibration) yields 0.8872 in the matched three-seed configuration of the ablation pipeline \citep{Ash2020warm}. The ordering establishes two points: calibration data are indispensable (+0.18 over zero-shot), and pretraining with the shrink-perturb bridge preserves a further +0.0040 over scratch calibration, a modest but reproducible protective effect.''',
   'B1 ladder harmonized')

F(r'''The transfer-protocol waterfall isolates the two mechanism components: naive continued pretraining without shrink-perturb lands at 0.8654, restoring shrink-perturb before calibration recovers +0.0178 to 0.8832, and completing the P3 protocol (pretraining plus gentle calibration) adds a further +0.0040 to 0.8872 (Figure \ref{fig:fig6}J).''',
   r'''The transfer-protocol waterfall isolates the two mechanism components: naive continued pretraining without shrink-perturb lands at 0.8654, restoring shrink-perturb before calibration recovers +0.0178 to 0.8832, and completing the P3 protocol (pretraining plus gentle calibration) adds a further +0.0040 to 0.8872; the headline five-seed value in Table \ref{tab:headline} (0.8917) comes from the final production configuration and is not directly comparable to the matched ablation pipeline (Figure \ref{fig:fig6}J).''',
   'B2 ablation-vs-headline note')

# ===== C. EF@10 definition =====
F(r'''with $K=10$. Uncertainty for model-vs-baseline AUROC deltas is quantified by 200-repetition bootstrap over held-out samples (percentile confidence intervals).''',
   r'''with $K=10$; EF is computed on the continuous prevalence ranking, so it is not bounded by the prevalence of the binarized endpoints used for AUROC and MCC. Uncertainty for model-vs-baseline AUROC deltas is quantified by 200-repetition bootstrap over held-out samples (percentile confidence intervals). MCC thresholds are selected post hoc on each evaluation split and are therefore optimistic; AUROC and EF are threshold-free.''',
   'C1 EF definition + MCC limitation')

# prior of 0.63 -> mean cohort prevalence
F(r'''reaching 0.90 in the top decile against a prior of 0.63 (Figure \ref{fig:fig5}J)''',
   r'''reaching 0.90 in the top decile against a mean cohort prevalence of 0.63 (Figure \ref{fig:fig5}J)''',
   'C2 MyImm prior wording')

# ===== D. 0.9271 oracle disclosure =====
F(r'''Within-segment landscape skill is evaluated on the 171 segments with at least 40 variants using per-segment five-fold splits of a segment-local model, reporting per-segment AUROC and Spearman $\rho$.''',
   r'''Within-segment landscape skill is evaluated on the 171 segments with at least 40 variants using per-segment five-fold splits of a segment-local model, reporting per-segment AUROC and Spearman $\rho$. Because these folds are row-wise within each segment, the 0.9271 figure is an interpolative upper bound on the training distribution rather than a transfer estimate; the grouped-trained global model scores held-out mutations at 0.8314 by ISM, which we report as the model's honest within-segment skill.''',
   'D1 oracle disclosure in Methods')

F(r'''Within-segment DMS (171 segments) & 0.9271 (median)''',
   r'''Within-segment DMS (171 segments; segment-local oracle) & 0.9271 (median)''',
   'D2 table row label')

# ===== E. Circular-DMS softening =====
F(r'''This cross-validation against experimental landscapes provides independent evidence that the model's predictions reflect biological reality rather than dataset-specific artifacts.''',
   r'''This consistency with experimentally characterized landscapes supports the model's rankings, while remaining a within-distribution check rather than external validation.''',
   'E1 intro contribution 3')

F(r'''Third, the model's knowledge is biological, and the framework verifies it against experiments.''',
   r'''Third, the model's knowledge is biological, and the framework is consistent with experimental landscapes.''',
   'E2 discussion lead')

F(r'''This convergence between computational prediction and experimental measurement strengthens both: the model learns what experiments measure, and experiments confirm what the model predicts \citep{DoudMichael201604,Lee201817,Fowler201407,Starr202005,Greaney202111}.''',
   r'''This agreement indicates that the model tracks the same measurement distribution that experiments sample; because the landscape analysis reuses PEDS measurements, we treat it as a consistency check rather than independent validation \citep{DoudMichael201604,Lee201817,Fowler201407,Starr202005,Greaney202111}.''',
   'E3 convergence circularity')

# ===== F. cohort-relative abstract + HLA wording =====
F(r'''within a joint classification--regression head to predict the immunoprevalence of peptide epitopes directly from amino acid sequence.''',
   r'''within a joint classification--regression head to predict cohort-relative immunoprevalence of peptide epitopes from amino acid sequence, using a small labeled calibration slice of each new cohort.''',
   'F1 abstract cohort-relative')

F(r'''whereas EpiCENSUS ranks by population-level recognition, incorporating the HLA distribution, antigen-processing efficiency, and immune-repertoire history that together determine who actually responds''',
   r'''whereas EpiCENSUS ranks by population-level recognition, implicitly reflecting the average HLA background and exposure history of the calibration cohort, which the model cannot observe per individual''',
   'F2 HLA wording')

# ===== G. infant cohort maternal IgG =====
F(r'''(iii) MyImm comprises 15{,}000 peptides profiled in an infant cohort.''',
   r'''(iii) MyImm comprises 15{,}000 peptides profiled in an infant cohort. Given transplacental maternal IgG transfer, infant reactivity partly reflects maternally derived serology; we therefore interpret MyImm as a cross-age-group, cross-cohort test of the calibration protocol rather than a fully population-independent replication.''',
   'G1 maternal IgG')

F(r'''these measurements establish cross-platform, cross-population, cross-antigen-domain transfer''',
   r'''these measurements establish cross-platform, cross-cohort, cross-antigen-domain transfer''',
   'G2 cross-population wording')

# ===== H. linear-peptide scope =====
F(r'''The scope of the claims is defined by what is measured. EpiCENSUS predicts cohort-relative immunoprevalence, the fraction of a specific donor population that reacts above a platform-specific background, and it does so across two display-platform families and three antigenic domains; extending to full-length protein arrays and bead-based multiplex assays is the natural next test.''',
   r'''The scope of the claims is defined by what is measured. All labels derive from antibody binding to linear synthetic peptides displayed on phage; conformational and glycan-dependent epitopes are invisible to this assay, and observed reactivity conflates titer, avidity, and display efficiency. EpiCENSUS therefore predicts cohort-relative immunoprevalence as measured by PhIP-seq/VirScan-type linear-peptide assays, the fraction of a specific donor population that reacts above a platform-specific background, and it does so across two display-platform families and three antigenic domains; extending to full-length protein arrays and bead-based multiplex assays is the natural next test.''',
   'H1 linear-peptide scope')

# household clustering
F(r'''Finally, the within-segment landscape model is trained per segment and is a validation instrument rather than a deployment artifact.''',
   r'''Finally, the within-segment landscape model is trained per segment and is a validation instrument rather than a deployment artifact, and the PEDS donors, being household members, cluster within families; no household-level adjustment was applied.''',
   'H2 household clustering')

# ===== I. sticky peptide / cysteine honesty =====
F(r'''This two-regime structure reconciles sticky-peptide artifacts known from peptide-array quality control with genuinely transferable charge-driven recognition:''',
   r'''This two-regime structure reconciles sticky-peptide artifacts known from peptide-array quality control with transferable charge-driven recognition; part of the sequence signal reflects avoidance of assay artifacts rather than antigenicity, and we do not claim the anti-hydrophobic tilt is antigenic:''',
   'I1 sticky honesty')

F(r'''The residue-level rules, a transferable cationic and branched preference (K$>$C$>$R$>$L/I/V) under the grouped lens and a segment-restricted aromatic (W/M) effect under the row-level lens, give experimentalists directly testable hypotheses about which substitutions will move population recognition''',
   r'''The residue-level ordering (K$>$C$>$R$>$L/I/V under the grouped lens) and a segment-restricted aromatic (W/M) effect under the row-level lens give experimentalists hypotheses to test; the cationic component (K, R) is the biologically motivated part of the ranking, whereas cysteine's high rank likely reflects display and oxidation chemistry, and the ordering derives from in-silico deletions that are out of distribution relative to alanine-scan training''',
   'I2 cysteine honesty')

F(r'''The residue-level attribution also echoes a long tradition linking charged and hydrophobic residues to antibody binding through electrostatic complementarity \citep{Starr202005,DoudMichael201604,Hopp1981antigenic,Parker1986hydrophilicity}, grounding the K$>$C$>$R$>$L/I/V hierarchy in established immunochemistry \citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111,Peacock202412}.''',
   r'''The cationic component of the residue-level attribution echoes a long tradition linking charged residues to antibody binding through electrostatic complementarity \citep{Starr202005,DoudMichael201604,Hopp1981antigenic,Parker1986hydrophilicity}, while we attribute the remaining ordering to assay chemistry pending experimental test \citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111,Peacock202412}.''',
   'I3 immunochemistry claim softened')

# ===== J. public-epitope bridge hedge =====
F(r'''Finally, the model recognizes public epitopes when it sees them. Among the 544 PEDS wildtypes, 40 correspond exactly to peptides present in the VRC2 panel (56 rows), and these public-epitope wildtypes receive substantially higher EpiCENSUS scores than the remaining VRC2 peptides (median shift +0.76; Figure \ref{fig:fig8}J)''',
   r'''Finally, the model scores public epitopes favorably. Among the 544 PEDS wildtypes, 40 correspond to peptides present in the VRC2 panel (spanning 56 rows; 39 unique matching peptides were excluded in the clean-subset analysis of Figure \ref{fig:fig4}E), and these wildtypes receive higher EpiCENSUS scores than the remaining VRC2 peptides (median shift +0.76; Figure \ref{fig:fig8}J). Because wildtype-proximal variants participated in pretraining, this shift is consistent with, and not solely demonstrative of, cross-platform public-epitope recognition''',
   'J1 bridge hedge')

# ===== K. orthogonality / mechanistic softening =====
F(r'''The calibration subspace dimensionality is quantified by counting overlaps between top-200 attribution and top-200 movement dimensions against a random expectation of $\approx 6$, providing a formal test of orthogonality:''',
   r'''The calibration subspace dimensionality is quantified by counting overlaps between top-200 attribution and top-200 movement dimensions against a random expectation of $\approx 6$:''',
   'K1 formal test -> removed')

F(r'''where $\delta_{\mathrm{overlap}} \approx 0$ confirms the attribution-calibration dissociation observed empirically.''',
   r'''where $\delta_{\mathrm{overlap}} \approx 0$ indicates no detectable alignment between the two dimension sets.''',
   'K2 confirms -> indicates')

F(r'''This dissociation, a stable reading lens untouched by calibration, and a calibration subspace that reshapes cohort-specific decision geometry, provides a mechanistic account of the transfer ladder in Figure \ref{fig:fig4}F:''',
   r'''This pattern, a stable reading lens untouched by calibration and a calibration subspace showing no detectable alignment with attribution dimensions, offers a consistent account of the transfer ladder in Figure \ref{fig:fig4}F:''',
   'K3 mechanistic -> consistent')

F(r'''This dissociation between what a model reads and what calibration rewrites has not previously been demonstrated in immunological prediction''',
   r'''This apparent dissociation between what a model reads and what calibration rewrites has, to our knowledge, not previously been examined in immunological prediction''',
   'K4 novelty softened')

# ===== L. rank loss Methods note =====
F(r'''where $g_\theta$ is the head, $z_i$ its logit, $\sigma$ the logistic function, and $\mathcal{P}$ a minibatch of label-discordant pairs \citep{Vaswani201701,HeKaiming201503,Srivastava2014dropout}.''',
   r'''where $g_\theta$ is the head, $z_i$ its logit, $\sigma$ the logistic function, and $\mathcal{P}$ a minibatch of label-discordant pairs \citep{Vaswani201701,HeKaiming201503,Srivastava2014dropout}. The auxiliary rank term was evaluated as a configuration variant and excluded from the final model (section 3.4).''',
   'L1 rank loss note')

# ===== M. hfc undefined + Dolphyn citation =====
F(r'''were trained on 21-dimensional composition features under the identical protocol (hfc pretraining plus 20\% calibration) as previously described for this data family.''',
   r'''were trained on 21-dimensional composition features under the identical protocol (internal pretraining plus 20\% calibration) as EpiCENSUS. Below-chance AUROC for the residue-propensity and presentation tools reflects label--tool mismatch; these rows are reference points rather than competitive baselines.''',
   'M1 hfc removed + reference-point note')

F(r'''attains 0.8295 AUROC (MCC 0.4340, $\rho$ = 0.5098), which EpiCENSUS exceeds by +0.032 AUROC''',
   r'''attains 0.8295 AUROC (MCC 0.4340, $\rho$ = 0.5098), which EpiCENSUS exceeds by +0.032 AUROC; this is our re-implementation of the source paper's baseline under grouped cross-validation, not its originally published figure''',
   'M2 re-implementation disclosure')

# ===== N. softening universal claims =====
F(r'''at accuracy levels that clear every published baseline on every cohort tested''',
   r'''at accuracy levels that exceeded every baseline we tested on every cohort''',
   'N1 discussion lead')

F(r'''It beats every published baseline on three human cohorts across two serological platforms''',
   r'''It outperformed every baseline we tested on three human cohorts across two serological platforms''',
   'N2 conclusion lead')

F(r'''and defeating every classical, fused, and named baseline tested, including BepiPred-3.0 and MHCFlurry-2.0.''',
   r'''and outperforming every classical, fused, and named baseline we tested.''',
   'N3 abstract named-baseline drop')

# 16 AUROC points
F(r'''a discrepancy of more than 12 AUROC points''', r'''a discrepancy of roughly 16 AUROC points''', 'N4 16 points results')
F(r'''show that random splitting inflates apparent accuracy by more than 12 AUROC points''', r'''show that random splitting inflates apparent accuracy by roughly 16 AUROC points''', 'N5 16 points intro')

# CMV genus harmonize
F(r'''Per-genus performance was uniform (CMV 0.8760,''', r'''Per-genus performance was uniform (CMV 0.8759,''', 'N6 CMV 0.8759')

# eleven models
F(r'''Ranked lollipop of AUROC for eleven models on an axis broken at 0.50--0.62''',
   r'''Ranked lollipop of AUROC for all evaluated models on an axis broken at 0.50--0.62''', 'N7 eleven models')

# Fig4H 11 models in caption handled above; Fig4E 39 peptides kept

# ===== O. feature-selection disclosure =====
F(r'''selected from a 30-dimensional candidate block by ranking features on their standardized shift between internal and VRC2 distributions and keeping the 27 lowest-shift features''',
   r'''selected from a 30-dimensional candidate block by ranking features on their standardized shift between internal and VRC2 marginal distributions (no labels used) and keeping the 27 lowest-shift features; the all-30 ablation in Table \ref{tab:ablations} bounds any selection effect''',
   'O1 feature selection disclosure')

# reproducibility softening
F(r'''every figure regenerates from source scripts that load the released result files directly, and a data-authenticity audit re-derives all headline numbers from per-sample prediction files with assertions against the released result JSONs.''',
   r'''every figure regenerates from source scripts that load the released result files directly, and a data-authenticity audit re-derives all headline numbers from per-sample prediction files; code and per-sample predictions will be deposited on acceptance.''',
   'O2 reproducibility')

# ===== citation relevance swaps =====
# CV group trim
F(r'''\citep{Kapoor2023leakage,Aghanim202072,Biau201682,Guo2020120,James201377,Long2020116,Long2020117}.''',
  r'''\citep{Kapoor2023leakage,Biau201682,James201377}.''', 'P1 CV group trimmed')
# Intro display-scale group: remove Bateman(InterPro)+Belgiu(RF remote sensing)
F(r'''\citep{J2015114,Larman2011130,Vatti201755,Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Shereen202041,Smatti2018132,Bateman2024102,Belgiu201679,Cao2022143,Townsend2021145,Nayfach2021140}.''',
  r'''\citep{J2015114,Larman2011130,Vatti201755,Briney201951,Chen201853,Forte2020135,Lu202043,Marsico2017134,Shereen202041,Smatti2018132,Temmam2022128,Yadegar2024131,Cao2022143,Townsend2021145,Nayfach2021140}.''',
  'P2 intro virome group: -InterPro -RFremote +metagenomics +phage')
# serosurveillance groups: remove ResNet/AlphaFold
F(r'''\citep{Larman2011130,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143,Szklarczyk202297,DallaTorre2024110,Planas2021125,HeKaiming201602,Pollard2021vaccinology}''',
  r'''\citep{Larman2011130,Walls202038,Lan202039,BushmanFrederic2021136,Cao2022143,Szklarczyk202297,DallaTorre2024110,Planas2021125,Pollard2021vaccinology,Merchant2023103}''',
  'P3 serosurveillance group -ResNet +Merchant')
F(r'''\citep{Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123,Brandes2022106,Senior202059,Crotty2015tfh}''',
  r'''\citep{Africa2021126,Consiglio2020124,Faria2021121,Fontanet2021127,Goel2021123,Brandes2022106,Crotty2015tfh}''',
  'P4 conclusion group -AlphaFold')
# relevant additions: scipy/scikit-image in implementation; RF review at baselines; varimp in interpretability; class imbalance at 3.1
F(r'''All models were implemented in PyTorch and scikit-learn.''',
  r'''All models were implemented in PyTorch and scikit-learn \citep{Virtanen202071,Walt201478,Pedregosa201270}.''',
  'P5 scipy/skimage')
F(r'''Eight classical models (ridge, logistic regression, random forest, support vector machine, histogram gradient boosting, $k$-nearest neighbors, multilayer perceptron, Gaussian naive Bayes) were trained''',
  r'''Eight classical models (ridge, logistic regression, random forest \citep{Cutler200781}, support vector machine, histogram gradient boosting, $k$-nearest neighbors, multilayer perceptron, Gaussian naive Bayes) were trained''',
  'P6 RF review')
F(r'''SHAP values use the DeepExplainer on the fused head.''',
  r'''SHAP values use the DeepExplainer on the fused head, and permutation-style importance is contextualized against random-forest variable-importance methodology \citep{Strobl200783}.''',
  'P7 varimp')
F(r'''Because the binary endpoint (top-quintile reactivity) is highly imbalanced within segments''',
  r'''Because the binary endpoint (top-quintile reactivity) is highly imbalanced within segments \citep{Johnson201987}''',
  'P8 imbalance')

open(p, 'w', encoding='utf-8').write(t)
ok = sum(1 for f in fixes if f.startswith('OK'))
print(f'applied {ok}/{len(fixes)} fixes')
for f in fixes:
    if f.startswith('MISS'):
        print(f)
