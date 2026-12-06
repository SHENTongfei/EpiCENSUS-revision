# -*- coding: utf-8 -*-
"""Add Discussion paragraph on WHY the model is strong & each BLM tower's role,
with citations to foundational BLM papers. Edits body_fixed_final.tex (the source)."""
import re
p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()

para = r'''
The strength of EpiCENSUS rests on the complementary information that each encoder in the six-tower stack contributes. ProtT5-XL (ProtTrans) encodes deep evolutionary and structural context with the broadest coverage of sequence space among the towers \citep{Elnaggar2021101}. The ESM2 family, spanning three orders of magnitude of scale within a single architecture, encodes the same biochemistry at different resolutions: the ESM2-3B and ESM2-650M towers capture the richest residue co-evolution and structure-aware signal \citep{LinZeming202396}, while the smaller ESM2-150M and ESM2-35M towers supply a stable, low-variance baseline that anchors the ensemble in the medium-scale regime. Ankh was developed specifically to retain long-range evolutionary information and long-context dependencies \citep{ElnaggarAhmed202395}, which is well matched to the long gut-phage protein segments that dominate the internal benchmark. Because these encoders were each pretrained on different subsets of sequence data with different objectives, their concatenation diversifies the inductive biases the fusion head can exploit, and the drop-one ablations confirm that every tower contributes a measurable and partly orthogonal component of the predictive signal. This architectural rationale is consistent with the broader finding that ensembles of diverse protein language models beat any single encoder on biological prediction tasks \citep{Rives2021esm,Hie2023111,Brandes2022106} and explains in concrete terms why the six-tower lens generalizes across cohorts and platforms.
'''

# Insert after the "delimit what PLM embeddings do and do not encode" paragraph
anchor1 = 'A new cohort therefore requires only a small calibration panel'
anchor_end = 'experiments confirm what the model predicts'
# Find the end of that paragraph (it ends before "The practical value follows")
marker = r'The practical value follows directly from the enrichment numbers.'
i = t.find(marker)
if i > 0:
    t = t[:i] + para.strip() + '\n\n' + t[i:]
    print('inserted tower-role paragraph before "The practical value..." at', i)
else:
    print('MARKER NOT FOUND')

open(p, 'w', encoding='utf-8').write(t)

# verify
bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', t) for k in m.split(',') if k.strip())
inv = used - bk
print('after insert: unique cites =', len(used), 'invalid =', sorted(inv))
for k in ['Elnaggar2021101','LinZeming202396','ElnaggarAhmed202395','Rives2021esm','Hie2023111','Brandes2022106']:
    print(f'  {k} in bib: {"YES" if k in bk else "NO"}, in text: {"YES" if k in used else "NO"}')