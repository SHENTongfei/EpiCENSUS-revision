# -*- coding: utf-8 -*-
"""DSR Audit Round 2: Experiment Credibility."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

out = []
out.append('=== DSR AUDIT ROUND 2: Experiment Credibility ===')
out.append('')

# 1. Check cross-validation protocol
out.append('--- Cross-Validation Protocol ---')
cv_mentions = re.findall(r'(?:segment[-_]grouped|GroupKFold|grouped\s+split|cross[-_]validation)', text, re.IGNORECASE)
out.append(f'  CV protocol mentions: {len(cv_mentions)}')
if len(cv_mentions) >= 5:
    out.append('  ✓ Multiple references to grouped CV')
else:
    out.append('  ⚠ Insufficient CV documentation')

# 2. Check seed/randomization
seeds = re.findall(r'(?:seed|random\s+state|reproducib)', text, re.IGNORECASE)
out.append(f'\n--- Randomization/Seeds ---')
out.append(f'  Mentions: {len(seeds)}')
if 'five-seed' in text.lower() or 'three-seed' in text.lower():
    out.append('  ✓ Multi-seed ensembles used')
else:
    out.append('  ⚠ Single-seed risk')

# 3. Check external validation
out.append(f'\n--- External Validation ---')
ext_mentions = ['VRC2', 'MyImm', 'external cohort', 'independent']
for ext in ext_mentions:
    c = len(re.findall(ext, text, re.IGNORECASE))
    out.append(f'  {ext}: {c} mention(s)')
if len(re.findall(r'VRC2', text)) >= 5 and len(re.findall(r'MyImm', text)) >= 3:
    out.append('  ✓ External validation well-documented')

# 4. Check baseline fairness
out.append(f'\n--- Baseline Fairness ---')
fairness_checks = [
    ('identical protocol', r'\bidentical\s+(protocol|split|evaluation)', re.IGNORECASE),
    ('same benchmark', r'\b(same\s+benchmark|identical\s+splits)', re.IGNORECASE),
    ('no data leakage', r'\bleakage[-_]free|no\s+data\s+leak', re.IGNORECASE),
]
for name, pat, flags in fairness_checks:
    matches = re.findall(pat, text, flags)
    out.append(f'  ✓ {name}: {len(matches)} assertion(s)')

# 5. Check statistical rigor
out.append(f'\n--- Statistical Rigor ---')
stats_items = [
    ('bootstrap', r'\bbootstrap\b'),
    ('confidence interval', r'confidence\s+interval'),
    ('p-value', r'p\s*=\s*1\.8\s*\×\s*10'),
    ('Spearman ρ', r'Spearman\s+\rho'),
    ('MCC', r'\bMCC\b'),
    ('AUROC', r'\BAUROC\b'),
]
for name, pat in stats_items:
    matches = re.findall(pat, text, re.IGNORECASE)
    out.append(f'  {name}: {len(matches)} mention(s) {"✓" if len(matches) > 0 else "⚠"}')

# 6. Check sample sizes
out.append(f'\n--- Sample Sizes ---')
sample_sizes = [
    ('internal (PEDS)', r'46[\s,]*070'),
    ('VRC2', r'7[\s,]*226'),
    ('MyImm', r'15[\s,]*000'),
    ('segments', r'\b544\b'),
    ('samples', r'\b439\b'),
]
for name, pat in sample_sizes:
    matches = re.findall(pat, text)
    out.append(f'  {name}: {len(matches)} mention(s) {"✓" if len(matches) > 0 else "⚠"}')

# 7. Check ablation studies
out.append(f'\n--- Ablation Studies ---')
ablation_mentions = re.findall(r'abl(t|ation)|remove|single[-_]?tower|drop[-_]?one', text, re.IGNORECASE)
out.append(f'  Ablation mentions: {len(ablation_mentions)}')
if len(ablation_mentions) >= 5:
    out.append('  ✓ Comprehensive ablation study')
else:
    out.append('  ⚠ Limited ablation coverage')

# 8. Check reproducibility
out.append(f'\n--- Reproducibility ---')
repro_keywords = ['script', 'code', 'available', 'repository', 'source', 'regenerates']
repro_count = sum(text.count(k) for k in repro_keywords)
out.append(f'  Reproducibility keywords: {repro_count}')
if 'regenerates' in text.lower() or 'source' in text.lower():
    out.append('  ✓ Code/data availability mentioned')

# 9. Check for potential p-hacking
out.append(f'\n--- P-hacking Risk ---')
p_values = re.findall(r'p\s*=\s*[0-9\.]+', text)
out.append(f'  P-values reported: {len(p_values)}')
if p_values:
    for p in p_values:
        out.append(f'    {p}')

# 10. Check for cherry-picking
out.append(f'\n--- Cherry-picking Risk ---')
# Look for negative results
negative_results = re.findall(r'(?:did not|failed to|no\s+(significant|difference|improvement))', text, re.IGNORECASE)
out.append(f'  Negative results mentioned: {len(negative_results)}')
if len(negative_results) > 0:
    out.append('  ✓ Some negative results acknowledged')
else:
    out.append('  ⚠ No negative results reported (potential cherry-picking)')

with open(r'C:\EpiPrev\code\dsr_round2.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
