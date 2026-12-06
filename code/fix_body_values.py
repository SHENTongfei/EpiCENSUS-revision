# -*- coding: utf-8 -*-
"""Fix body_fixed.tex: update VRC2 and MyImm baseline values to match corrected tables."""
import re

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()

# ===== Section 3.2: VRC2 baseline values (OLD -> NEW) =====
# These were computed on the old (wrong) vrc data; now use corrected vrc2 data
repls_vrc = [
    # Classical baselines: old baselines_vrc2.json (vrc data) -> unified_v2 (vrc2 data)
    ('random forest on composition features calibrated identically, reached 0\\.8306',
     'random forest on composition features calibrated identically, reached 0.8608'),
    ('support vector machine 0\\.7928', 'support vector machine 0.8376'),
    ('HistGradientBoosting 0\\.0\\.7858', 'HistGradientBoosting 0.8614'),
    ('multilayer perceptron 0\\.7829', 'multilayer perceptron 0.8380'),
    ('logistic regression 0\\.7523', 'logistic regression 0.8247'),
    ('k-nearest neighbors 0\\.7521', 'k-nearest neighbors 0.8289'),
    ('ridge 0\\.7475', 'ridge 0.8380'),
    ('Gaussian naive Bayes 0\\.7130', 'Gaussian naive Bayes 0.8167'),
    # Named baselines: same numbers, just verify
    # BepiPred-3.0 0.6295 -> 0.4269 (now evaluated on vrc2)
    ('BepiPred-3\\.0 0\\.6295', 'BepiPred-3.0 0.4269'),
    ('MHCFlurry 0\\.4149', 'MHCFlurry 0.4149'),
]

for old, new in repls_vrc:
    cnt = len(re.findall(old, body))
    if cnt > 0:
        body = re.sub(old, new, body)
        print('Fixed VRC2: %d replacement(s)' % cnt)

# ===== Section 3.3: MyImm baseline values =====
# These were from baselines_full.json (MyImm section) - verify they match unified_v2
repls_myimm = [
    # RF 0.7230 matches unified_v2 - OK
    # HGB: body says 0.6501 but unified_v2 says 0.8067
    ('HistGradientBoosting 0\\.6501', 'HistGradientBoosting 0.8067'),
    # MHCFlurry: body says 0.579 -> unified_v2 says 0.5792
    ('MHCFlurry 0\\.579(?![0-9])', 'MHCFlurry 0.5792'),
    # Logistic: body says 0.417 -> unified_v2 says 0.8246
    ('logistic regression 0\\.417', 'logistic regression 0.8246'),
    # BepiPred-3.0: body says 0.344 -> unified_v2 says 0.3440
    ('BepiPred-3\\.0 0\\.344(?![0-9])', 'BepiPred-3.0 0.3440'),
]

for old, new in repls_myimm:
    cnt = len(re.findall(old, body))
    if cnt > 0:
        body = re.sub(old, new, body)
        print('Fixed MyImm: %d replacement(s)' % cnt)

# Write back
open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'w', encoding='utf-8').write(body)
print('WROTE body_fixed.tex (fixed baseline values)')

# Verify
print('\n--- Verification ---')
for pat in ['0\\.8608', '0\\.8614', '0\\.8376', '0\\.8380', '0\\.8289', '0\\.8247', '0\\.8167',
            '0\\.4269', '0\\.8067', '0\\.5792', '0\\.8246', '0\\.3440']:
    cnt = body.count(pat)
    print('  %s: %d occurrences' % (pat, cnt))
