import os, shutil, zipfile, subprocess, re
from pathlib import Path

root = Path(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS')
front = root / 'frontiers'
# Current authoritative files
main_src = front / 'main.tex'
bib_src = front / 'references.bib'
cls_src = front / 'FrontiersinHarvard.cls'
bst_src = front / 'Frontiers-Harvard.bst'

# Remove stale duplicates from delivery root
remove_names = [
    'body_fixed.tex','body_final.tex','manuscript_body.tex','body_fixed_humanized.tex',
    'body_fixed_polished.tex','supplementary.tex','tables.tex','main.pdf',
    'EpiCENSUS_manuscript.preview.pdf','REPORT_old.md'
]
for name in remove_names:
    p = root/name
    if p.exists():
        if p.is_dir(): shutil.rmtree(p)
        else: p.unlink()
# Remove old nested build folder to ensure one main body only
if front.exists():
    # Copy canonical assets first
    shutil.copy2(main_src, root/'main.tex')
    shutil.copy2(bib_src, root/'references.bib')
    shutil.copy2(cls_src, root/'FrontiersinHarvard.cls')
    shutil.copy2(bst_src, root/'Frontiers-Harvard.bst')
    for n in ['logo1.eps','logo1.pdf','logo2.eps','logo2.pdf','logos.eps','logos.pdf','YM-logo.eps','YM-logo.pdf']:
        if (front/n).exists(): shutil.copy2(front/n, root/n)
    shutil.rmtree(front)
# Keep figures only once; ensure placeholders and all result PNGs exist
fig = root/'figures'
assert fig.exists()
# Add requested deliverables
prompt = r'''# EpiCENSUS pipeline and model-architecture figure prompt

## Global visual specification
Create two publication-ready vector figures for a Frontiers in Immunology original research article. Use a clean scientific layout, white background, restrained blue/teal/gray palette, one sans-serif font, no 3-D effects, no decorative icons, no gradients, and no unsupported biological claims. Keep every label readable at single-column width. Use the exact model names and dimensions below. The figures must communicate evidence and data flow, not marketing language.

## Figure 1 — Study pipeline
Horizontal left-to-right pipeline with six clearly separated stages:

1. **Cohort and peptide inputs**
   - PEDS: 46,070 alanine-scan peptides, 544 gut-phage protein segments, 439 healthy family members, PhIP-seq.
   - VRC2: 7,226 viral peptides, VirScan-type panel, CMV/EBV/enterovirus.
   - MyImm: 15,000 peptides, independent infant cohort.
   - Show each dataset as a labeled input card, not as an unlabeled database icon.

2. **Label construction and leakage control**
   - Continuous cohort-relative reactivity Y.
   - Internal/MyImm top-quintile binary endpoint; VRC2 platform threshold.
   - Segment/parental-unit grouping and five-fold grouped cross-validation.
   - Explicit lock icon or boundary line between calibration and held-out external data; do not imply that labels from the held-out set enter training.

3. **Sequence and feature representation**
   - Amino-acid peptide sequence enters six frozen protein-language-model towers.
   - Parallel physicochemical invariant block (27 dimensions).
   - Parallel Dolphyn-style handcrafted feature block (580 dimensions).
   - Label the outputs and dimensions exactly.

4. **EpiCENSUS fusion and prediction**
   - ProtT5-XL, ESM2-650M, ESM2-150M, ESM2-35M, Ankh, ESM2-3B.
   - Mean pooling → per-dimension z-score → concatenation.
   - Fusion MLP: 256 → 128 → 64, dropout 0.35/0.175.
   - Joint classification/regression/ranking training objective.
   - Hybrid output: fused neural head 70%, HGB 15%, Dolphyn-RF 15%.

5. **Cross-cohort transfer**
   - Frozen encoder stack.
   - Shrink-perturb update.
   - 20% calibration / 80% held-out evaluation.
   - Five-seed external prediction ensemble.
   - Draw a clear boundary showing that the held-out 80% is not used for calibration.

6. **Evidence and biological readouts**
   - Internal benchmark, VRC2, MyImm performance.
   - Attribution lens and calibration-movement analysis.
   - Within-segment landscape consistency check, residue-removal analysis, public-epitope overlap.
   - End with the bounded application: epitope-prioritized high-throughput serosurveillance.

Use arrows with one direction. Every arrow must have a meaningful input/output label. Keep Figure 1 conceptual; do not place detailed ROC curves or performance numbers in it.

## Figure 2 — EpiCENSUS model architecture
Use a layered architecture diagram, preferably a wide landscape layout:

**Layer 1: input**
- Peptide sequence s_i, variable peptide length.
- Optional small annotation: cohort label is used only for supervised calibration/training, not as an input feature at inference.

**Layer 2: six frozen encoder towers**
Six parallel, equal-width modules:
- ProtT5-XL — broad evolutionary/structural representation.
- ESM2-650M — high-capacity ESM2 representation.
- ESM2-150M — medium-scale ESM2 representation.
- ESM2-35M — compact ESM2 representation.
- Ankh — long-range evolutionary representation.
- ESM2-3B — largest ESM2 representation.
Each module shows: frozen checkpoint → mean pooling → z-score. Do not invent hidden dimensions; show only dimensions documented in the Methods if exact checkpoint output dimensions are confirmed.

**Layer 3: complementary feature blocks**
- Invariant physicochemical block: 27 dimensions, selected from 30 candidates by unlabeled distributional shift screening.
- Dolphyn-style handcrafted block: 580 dimensions.
- Use separate colors for learned PLM features and handcrafted/physicochemical features, with a legend.

**Layer 4: fusion**
- Concatenate six normalized tower vectors + invariant block + normalized handcrafted block.
- Label the operation “feature concatenation”; do not draw attention/transformer blocks inside the downstream MLP because they are not part of the reported head.

**Layer 5: prediction head**
- MLP 256 → 128 → 64.
- Dropout 0.35/0.175.
- Three supervised outputs/terms: binary endpoint, continuous prevalence, pairwise ranking auxiliary term evaluated as a variant.
- Clearly mark the final production configuration and the auxiliary-rank ablation so the reader does not confuse an evaluated variant with the final model.

**Layer 6: hybrid output**
- Neural prediction 70%.
- HGB prediction 15%.
- Dolphyn-RF prediction 15%.
- Weighted sum → cohort-relative immunoprevalence score.

**Transfer inset**
At the right or bottom, add a compact inset: pretrained head → shrink-perturb → 20% target calibration → 80% held-out prediction. Use a lock symbol for the frozen encoder stack and a dashed boundary around the held-out set.

## Export and acceptance
- Export SVG/PDF plus 600-dpi PNG.
- Verify that no labels overlap arrows or modules.
- Verify that all six towers are visible and named exactly once.
- Verify that the 70/15/15 blend and 20/80 split are legible.
- Do not add modules, losses, dimensions, biological mechanisms, or performance values not present in the manuscript.
'''
(root/'FIGURE_PROMPTS.md').write_text(prompt, encoding='utf-8')

code = r'''# EpiCENSUS model architecture reference (Methods-aligned pseudocode)
# This is a compact reference for drawing Figure 2. It is not a plotting script.
# It records the reported architecture and dimensions without inventing implementation details.

import torch
from torch import nn

class EpiCENSUSFusion(nn.Module):
    """Six frozen PLM towers + invariant physicochemical + Dolphyn-style blocks."""
    def __init__(self, tower_dims, invariant_dim=27, dolphyn_dim=580):
        super().__init__()
        # tower_dims must be read from the released checkpoints/embedding files.
        # The manuscript reports six towers: ProtT5-XL, ESM2-650M, ESM2-150M,
        # ESM2-35M, Ankh, and ESM2-3B.
        self.tower_norm = nn.ModuleList([nn.LayerNorm(d) for d in tower_dims])
        self.invariant_dim = invariant_dim
        self.dolphyn_dim = dolphyn_dim
        fused_dim = sum(tower_dims) + invariant_dim + dolphyn_dim
        self.head = nn.Sequential(
            nn.Linear(fused_dim, 256),
            nn.ReLU(),
            nn.Dropout(0.35),
            nn.Linear(256, 128),
            nn.ReLU(),
            nn.Dropout(0.175),
            nn.Linear(128, 64),
            nn.ReLU(),
        )
        self.binary_head = nn.Linear(64, 1)
        self.continuous_head = nn.Linear(64, 1)

    def forward(self, tower_vectors, invariant_features, dolphyn_features):
        # tower_vectors: list of mean-pooled, one vector per frozen PLM tower
        towers = [norm(v) for norm, v in zip(self.tower_norm, tower_vectors)]
        x = torch.cat(towers + [invariant_features, dolphyn_features], dim=-1)
        h = self.head(x)
        binary_logit = self.binary_head(h).squeeze(-1)
        prevalence_logit = self.continuous_head(h).squeeze(-1)
        return binary_logit, prevalence_logit


def hybrid_score(neural_probability, hgb_probability, dolphyn_rf_probability):
    # Final reported internal blend: 70/15/15.
    return (0.70 * neural_probability
            + 0.15 * hgb_probability
            + 0.15 * dolphyn_rf_probability)


def shrink_perturb(theta_pretrained, lam=0.7, sigma=0.05):
    # Reported transfer operation; calibration follows on 20% of the target cohort.
    noise = torch.randn_like(theta_pretrained) * sigma
    return (1.0 - lam) * theta_pretrained + lam * noise

# Reported training objective, written schematically:
# loss = BCE(binary_logit, binary_label)
#        + 0.3 * MSE(sigmoid(prevalence_logit), continuous_label)
#        + 0.1 * pairwise_rank_loss (evaluated variant)
'''
(root/'MODEL_ARCHITECTURE_REFERENCE.py').write_text(code, encoding='utf-8')

# verify one-main-file root
print('root files:', sorted(p.name for p in root.iterdir() if p.is_file()))
print('figures:', len(list((root/'figures').glob('*'))))
# compile clean root package once
os.chdir(root)
for f in ['main.aux','main.bbl','main.blg','main.out','main.log','main.pdf']:
    p=root/f
    if p.exists(): p.unlink()
for args in [['pdflatex','-interaction=nonstopmode','main.tex'],['bibtex','main'],['pdflatex','-interaction=nonstopmode','main.tex'],['pdflatex','-interaction=nonstopmode','main.tex']]:
    subprocess.run(args, capture_output=True, text=True)
print('root main.pdf:', (root/'main.pdf').exists())
# zip clean package (exclude aux/log/bbl/pdf? Include pdf + source and assets; no duplicate body)
zip_path = Path(r'C:\Users\TS\Desktop\EpiCENSUS_Final_Package.zip')
if zip_path.exists(): zip_path.unlink()
exclude = {'.aux','.bbl','.blg','.log','.out'}
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
    for p in root.rglob('*'):
        if p.is_file() and p.suffix not in exclude:
            z.write(p, p.relative_to(root.parent))
print('zip:', zip_path, zip_path.stat().st_size)
