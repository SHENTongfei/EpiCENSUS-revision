# -*- coding: utf-8 -*-
"""DSR Adversarial Audit Round 1: Logic漏洞 check."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

out = []
out.append('=== DSR AUDIT ROUND 1: Logic Vulnerability Check ===')
out.append('')

# 1. Check for logical contradictions
# Claim: "EpiCENSUS beats every published baseline"
if 'every published baseline' in text or 'every published baseline' in text.lower():
    out.append('✓ CLAIM: "beats every published baseline" - verify all baselines listed in Table 3')

# Check if any baseline is NOT defeated
baselines_in_text = re.findall(r'(BepiPred|MHCFlurry|Dolphyn|random forest|HistGradientBoosting|logistic regression|support vector|k-nearest|ridge|Gaussian naive)', text, re.IGNORECASE)
out.append(f'Baselines mentioned: {set(baselines_in_text)}')

# 2. Check numerical consistency
numbers = [
    ('internal AUROC 0.8615', r'0\.8615'),
    ('VRC2 AUROC 0.8917', r'0\.8917'),
    ('MyImm AUROC 0.8597', r'0\.8597'),
    ('within-segment AUROC 0.9271', r'0\.9271'),
    ('zero-shot 0.7069', r'0\.7069'),
    ('codon rho 0.1425', r'0\.1425'),
    ('n=46,070 peptides', r'46[\s,]*070'),
    ('n=7,226 VRC2', r'7[\s,]*226'),
    ('n=15,000 MyImm', r'15[\s,]*000'),
    ('544 segments', r'544'),
    ('439 samples', r'439'),
]

for desc, pat in numbers:
    matches = re.findall(pat, text)
    status = '✓' if len(matches) >= 1 else '⚠'
    out.append(f'  {status} {desc}: {len(matches)} occurrence(s)')

# 3. Check for unsupported superlatives
superlatives = [
    ('"most" + adjective', r'\b(most\s+\w+\s+important|most\s+\w+\s+significant|most\s+\w+\s+critical)\b'),
    ('"first" claim', r'\b(first\s+to\s+|first\s+demonstrat|first\s+show)\b'),
    ('"novel" claim', r'\b(novel|unprecedented|groundbreak)\b'),
    ('"only" claim', r'\b(only\s+method|only\s+approach|only\s+framework)\b'),
]

for name, pat in superlatives:
    matches = re.findall(pat, text, re.IGNORECASE)
    if matches:
        out.append(f'  ⚠ {name}: {len(matches)} found')
        for m in matches[:3]:
            out.append(f'    "{m}"')

# 4. Check causal language vs evidence
causal_claims = [
    ('causal', r'\b(causally|cause|causation|causal)\b', re.IGNORECASE),
    ('prove', r'\b(proven|proves|prove)\b', re.IGNORECASE),
    ('establishes (strong)', r'\bestablishes?\s+(that\s+)?\b', re.IGNORECASE),
]

for name, pat, flags in causal_claims:
    matches = re.findall(pat, text, flags)
    if matches:
        out.append(f'  ⚠ {name}: {len(matches)} found')
        for m in matches[:3]:
            out.append(f'    "{m}"')

# 5. Check for unsupported generalizations
generalizations = [
    ('beyond serosurveillance', r'\bbeyond\s+\w+.*broader\s+(implication|question|field)\b', re.IGNORECASE),
    ('all populations', r'\b(all\s+(populations|cohorts|individuals))\b', re.IGNORECASE),
    ('universal', r'\b(universal|universally)\b', re.IGNORECASE),
]

for name, pat, flags in generalizations:
    matches = re.findall(pat, text, flags)
    if matches:
        out.append(f'  ⚠ {name}: {len(matches)} found')

# 6. Check methodology claims
method_claims = [
    ('"leakage-free"', r'\bleakage[-_]free\b', re.IGNORECASE),
    ('"segment-grouped"', r'\bsegment[-_]grouped\b', re.IGNORECASE),
    ('"zero encoder retraining"', r'\bzero\s+encoder\s+retrain', re.IGNORECASE),
    ('"identical protocol"', r'\bidentical\s+(protocol|split|evaluation)', re.IGNORECASE),
]

for name, pat, flags in method_claims:
    matches = re.findall(pat, text, flags)
    out.append(f'  ✓ {name}: {len(matches)} use(s)')

# 7. Check for comparison validity
out.append('\n=== Comparison Validity ===')
if '0.8615' in text and '0.8295' in text:
    out.append('  ✓ Internal: EpiCENSUS 0.8615 > Dolphyn-RF 0.8295')
if '0.8917' in text and '0.6295' in text:
    out.append('  ✓ VRC2: EpiCENSUS 0.8917 > BepiPred 0.6295')
if '0.8597' in text and '0.344' in text:
    out.append('  ✓ MyImm: EpiCENSUS 0.8597 > BepiPred 0.344')

# 8. Check statistical claims
stats_claims = [
    ('p-value', r'p\s*=\s*1\.8\s*\×\s*10\{-?126\}'),
    ('confidence interval', r'confidence\s+interval'),
    ('bootstrap', r'bootstrap'),
    ('5-fold CV', r'five[-_]fold|5-fold'),
]

for name, pat in stats_claims:
    matches = re.findall(pat, text, re.IGNORECASE)
    out.append(f'  ✓ {name}: {len(matches)} mention(s)')

with open(r'C:\EpiPrev\code\dsr_round1.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
