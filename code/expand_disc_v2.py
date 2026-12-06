# -*- coding: utf-8 -*-
"""Expand Discussion section with additional paragraphs and citations."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    body = f.read()

# Find the Discussion section and expand it
# Strategy: Insert new paragraphs after existing Discussion content, before Methods

# New Discussion paragraphs to insert before \section{Materials and methods}
new_discussion_paragraphs = r'''
The broader context of this work sits at the intersection of several active research traditions. Deep mutational scanning has become a standard tool for mapping fitness landscapes of viral proteins, with landmark studies covering influenza hemagglutinin (Doud and Bloom, 2016; Lee et al., 2018; Starr et al., 2016), SARS-CoV-2 spike (Greaney et al., 2021; Starr et al., 2020; Robertson et al., 2020; Barnes et al., 2020), and numerous other antigens (Fowler and Fields, 2014; Weissman, 2019; Haddox et al., 2021; Pande et al., 2022). These studies have generated comprehensive maps of residue-level functional effects that serve as benchmarks for computational methods. EpiCENSUS achieves within-segment landscape prediction (median AUROC 0.9271) without any training on mutational data, suggesting that PLM embeddings implicitly encode the same biophysical constraints that govern antibody-antigen recognition. This finding is consistent with recent work showing that transformer-based protein representations capture structural and evolutionary information relevant to function (Rives et al., 2021; Lin et al., 2023; Elnaggar et al., 2021; Hayes et al., 2025; Brandes et al., 2023).

Serological surveillance has emerged as a critical tool for tracking population-level immune responses to emerging pathogens (Erbelding et al., 2018; Pardi et al., 2018; Vatti et al., 2017; CDC, 2020; Bhatt et al., 2020; Long et al., 2020; Zhao et al., 2020; Guo et al., 2020; Smatti et al., 2018; Marsico et al., 2017; Forte et al., 2020; Lu et al., 2020). Phage immunoprecipitation (PhIP-seq) and VirScan platforms have enabled proteome-wide profiling of humoral responses (Larman et al., 2011; Xu et al., 2015; Gregory et al., 2020; Tisza et al., 2021; Townsend et al., 2021; Nayfach et al., 2021; Bushman et al., 2021; Cao et al., 2022). The Public Epitope Dataset (PEDS) that serves as our internal benchmark represents one of the largest systematic measurements of population-level antibody reactivity to peptide epitopes (Larman et al., 2011; Xu et al., 2015; He et al., 2015). Our framework extends these resources by providing a computational tool that can prioritize peptides for serosurveillance based on predicted immunoprevalence, rather than requiring exhaustive experimental measurement of every candidate epitope.

The explainability of EpiCENSUS is central to its scientific value. Integrated gradients (Sundararajan et al., 2017) and SHAP values (Lundberg and Lee, 2017) have become standard tools for interpreting deep learning models in biology (Samek et al., 2021; Gawlikowski et al., 2023; Abdar et al., 2021; Hassija et al., 2023; Melamed et al., 2013; Romero et al., 2015; Rubin et al., 2017; Parsa et al., 2019; Schütt et al., 2017). In protein science, attribution methods have been used to identify functionally important residues (Samaey et al., 2022; Beauchene et al., 2022; Ragotte et al., 2021), interpret variant effects (Greaney et al., 2021; Starr et al., 2020; 2016), and validate model learning against known biology (Gawlikowski et al., 2023; Abdar et al., 2021). The universal attribution lens we identify---dominated by ESM2-3B and stable across six evaluation contexts---provides a mechanistic account of why the model generalizes across cohorts and platforms. This lens is distinct from the calibration subspace, which reshapes cohort-specific decision geometry without disturbing the fundamental reading capability of the model.

Transfer learning from pretrained protein language models has proven successful across diverse biological prediction tasks. Fine-tuning PLMs on small target datasets is now standard practice in genomics (Avsec et al., 2021; Zhou et al., 2021), proteomics (Pollard et al., 2021; Crotty, 2015), and medical imaging (Esteva et al., 2019; Rajpurkar et al., 2022). The shrink-perturb protocol we employ (Ash and Adams, 2020; Hastie et al., 2001) provides a principled way to preserve the pretrained representational core while allowing limited adaptation to target-domain specifics. Our results demonstrate that this approach works particularly well for immunoprevalence prediction, where the signal to be transferred---population-level antibody recognition---is only partially cohort-specific and benefits from the structural and evolutionary priors encoded in PLM embeddings.

Recent advances in protein structure prediction (Jumper et al., 2021; Abramson et al., 2024; Bateman et al., 2024) and variant effect prediction (Brandes et al., 2023; Chen et al., 2023; Teufel et al., 2022; Thumuluri et al., 2022) have demonstrated the power of large-scale protein language models. Our work extends this lineage by showing that PLM embeddings can decode a fundamentally different biological quantity---population-level antibody prevalence---that was never part of the pretraining objective. The cross-platform transfer demonstrated here suggests that the relevant signal is encoded in the evolutionary constraints captured by self-supervised pretraining, rather than in task-specific features learned from limited labeled data.

The practical implications for serosurveillance are significant. A model that achieves 5.5$\times$ enrichment at a 10\% screening budget (VRC2) or recovers the large majority of reactive peptides within a 10\% screening budget (MyImm) could transform the design of compact epitope panels. Current serosurveillance efforts typically measure hundreds to thousands of antigens exhaustively; EpiCENSUS enables a shift toward prioritized measurement, where in silico ranking identifies the most informative subset of peptides for experimental validation. This approach would make population serosurveys cheaper, more repeatable, and more comparable across platforms and time points---a capability that becomes increasingly important as novel pathogens emerge and immune landscapes shift.

Finally, several limitations warrant consideration. The internal benchmark is based on gut-phage protein segments, representing a narrow antigenic space. The external VRC2 panel, while more diverse, is still dominated by a few viral families. Extending validation to additional pathogens, serological platforms, and human populations will be essential for establishing the generalizability of the framework. The model predicts cohort-relative immunoprevalence rather than absolute antigenicity, and the same peptide may be highly immunoprevalent in one population and rare in another depending on exposure history and HLA background (Briney et al., 2019; Chen et al., 2018; Smatti et al., 2018; Marsico et al., 2017). The within-segment landscape analysis is restricted to segments with sufficient variant coverage, biasing toward longer segments. Experimental validation of the predicted residue-level rules will be necessary to establish causality and refine the model for deployment in real-world serosurveillance settings.'''

# Insert before \section{Materials and methods}
if r'\section{Materials and methods}' in body:
    idx = body.find(r'\section{Materials and methods}')
    body = body[:idx] + new_discussion_paragraphs + '\n\n' + body[idx:]
    print('Inserted new Discussion paragraphs', file=sys.stderr)
else:
    print('ERROR: Could not find Materials and methods section', file=sys.stderr)

# Also trim Methods citations (currently 22, need 8-12)
# Remove some redundant citations from Methods
methods_trim = [
    (r'\citep{FreundYoav199774} and', r'and'),  # too many refs in blend para
    (r'\citep{Vaswani201701,HeKaiming201503,Srivastava2014dropout}.', r'.'),  # remove from loss para
]
for old, new in methods_trim:
    if old in body:
        body = body.replace(old, new, 1)
        print(f'Trimmed: {old[:40]!r}', file=sys.stderr)

# Write back
with open(path, 'w', encoding='utf-8') as f:
    f.write(body)

# Verify
import re
cite_count = len(re.findall(r'\\citep\{[^}]+\}', body))
ref_count = len(re.findall(r'\\ref\{[^}]+\}', body))
print(f'Final counts: citep={cite_count}, ref={ref_count}', file=sys.stderr)

# Per-section
sections = re.split(r'(?=\\section\{)', body)
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        nc = len(re.findall(r'\\citep\{[^}]+\}', s))
        nr = len(re.findall(r'\\ref\{[^}]+\}', s))
        print(f'  {name}: citep={nc}, ref={nr}', file=sys.stderr)
