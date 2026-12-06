# -*- coding: utf-8 -*-
"""Fix title (EpiCENSUS: + hype DL terms + bio finding + subtle topic nod)
and compress abstract to published-FII length (~300 words). Update both
frontiers/main.tex (delivery) and body_fixed_final.tex (source)."""
import re

# ---------- 1. New title ----------
NEW_TITLE = 'EpiCENSUS: Explainable Deep Learning Fusion of Protein Language Models Deciphers Population-Level Antibody-Epitope Landscapes and Predicts Immunoprevalence across Serological Platforms'
NEW_RUNNING = 'EpiCENSUS decodes immunoprevalence from peptide sequence'

# ---------- 2. New compressed abstract (~300 words, published-FII length) ----------
NEW_ABSTRACT = r'''Population-level antibody reactivity to peptide epitopes encodes each individual's cumulative history of infection, colonization, and vaccination, yet no computational framework predicts how strongly a given epitope will be recognized across human cohorts, or how such recognition transfers between serological platforms. Here we present EpiCENSUS, an explainable deep learning framework that fuses six pretrained protein language model (PLM) encoders within a joint classification--regression head to predict the immunoprevalence of peptide epitopes directly from amino acid sequence. On a leakage-free internal benchmark of 46{,}070 alanine-scan peptides grouped into 544 phage-protein segments, EpiCENSUS reached an area under the receiver operating characteristic curve (AUROC) of 0.8615, exceeding the source paper's own published baseline (0.8295) under identical segment-grouped cross-validation. Without any encoder retraining, the model transferred to two external cohorts profiled on different serological technologies, reaching 0.8917 AUROC on a VirScan-derived viral panel (7{,}226 peptides) and 0.8597 on an independent infant-cohort panel (12{,}000 held-out peptides), defeating every classical, fused, and named baseline tested, including BepiPred-3.0 and MHCFlurry-2.0. The model internalized the antibody-prevalence mutational landscape of individual protein segments (median within-segment AUROC 0.9271), tracked experimentally measured alanine-scan effects (Spearman $\rho$ = 0.1425, $n$ = 27{,}913, $p$ = 1.8$\times$10$^{-126}$), and exposed a transferable residue-preference signature (K$>$C$>$R$>$L/I/V). Integrated gradients (IG) and Shapley additive explanations (SHAP) converged on a universal attribution lens dominated by the ESM2-3B tower (37--41\% of attribution mass), while calibration acted in a subspace almost disjoint from this lens. EpiCENSUS establishes that calibrated pretrained PLMs decode population-level antibody epitope landscapes across serological platforms, providing a practical foundation for high-throughput, epitope-prioritized serosurveillance.'''

def abstract_words(txt):
    plain = txt.replace('\\', ' ').replace('{', '').replace('}', '')
    plain = re.sub(r'\$[^$]*\$', 'X', plain)
    return len(plain.split())

print('new abstract word count:', abstract_words(NEW_ABSTRACT))

# ---------- 3. Patch frontiers/main.tex ----------
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

# 3a. title block (from \title[ to \author[)
m = re.search(r'\\title\[.*?\]\{%\s*\{\\helveticaitalic\{.*?\}\}\}\s*\n\\author', t, re.DOTALL)
if m:
    new_block = ('\\title[' + NEW_RUNNING + ']{%\n'
                 ' {\\helveticaitalic{' + NEW_TITLE + '}}}\n\\author')
    t = t[:m.start()] + new_block + t[m.end():]
    print('title block replaced')
else:
    print('TITLE BLOCK PATTERN MISS')

# 3b. pdftitle
t = re.sub(r'pdftitle=\{[^}]*\}', 'pdftitle={' + NEW_TITLE + '}', t)

# 3c. abstract
m2 = re.search(r'\\begin\{abstract\}.*?\\end\{abstract\}', t, re.DOTALL)
if m2:
    t = t[:m2.start()] + '\\begin{abstract}\n' + NEW_ABSTRACT + '\n\\end{abstract}' + t[m2.end():]
    print('abstract replaced')
else:
    print('ABSTRACT PATTERN MISS')

open(p, 'w', encoding='utf-8').write(t)

# ---------- 4. Patch source body_fixed_final.tex abstract ----------
src = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
s = open(src, encoding='utf-8').read()
m3 = re.search(r'\\begin\{abstract\}.*?\\end\{abstract\}', s, re.DOTALL)
if m3:
    s = s[:m3.start()] + '\\begin{abstract}\n' + NEW_ABSTRACT + '\n\\end{abstract}' + s[m3.end():]
    open(src, 'w', encoding='utf-8').write(s)
    print('source abstract updated')

# ---------- 5. sanity ----------
mm = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', open(p, encoding='utf-8').read(), re.DOTALL)
print('delivered abstract words:', abstract_words(mm.group(1)))
print('title in tex:', NEW_TITLE[:60], '...')