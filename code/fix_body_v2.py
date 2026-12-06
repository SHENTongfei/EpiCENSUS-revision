# -*- coding: utf-8 -*-
"""Fix remaining baseline values in body_fixed.tex."""
import re

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()

# Fix MyImm RF baseline: body says 0.7230 but correct value from unified_v2 is 0.8078
# Also fix "by +0.137 AUROC" -> correct margin is 0.8597 - 0.8078 = 0.0519
repls = [
    ('random forest, 0\\.7230', 'random forest, 0.8078'),
    ('by \\+0\\.137 AUROC', 'by +0.052 AUROC'),
]
for old, new in repls:
    cnt = len(re.findall(old, body))
    if cnt > 0:
        body = re.sub(old, new, body)
        print('Fixed: %d x "%s" -> "%s"' % (cnt, old, new))

open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'w', encoding='utf-8').write(body)
print('WROTE')
