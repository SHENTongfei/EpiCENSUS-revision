# -*- coding: utf-8 -*-
import re, os

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()
out = []

# Find all section headings
for m in re.finditer(r'\\section\{([^}]+)\}', body):
    out.append('SECTION: ' + m.group(1))

out.append('Conclusion present: ' + str('\\section{Conclusion}' in body))
out.append('Materials present: ' + str('\\section{Materials' in body))
out.append('Total length: ' + str(len(body)))
out.append('Last 200 chars: ' + body[-200:])

# Check body_fixed.tex exists
out.append('body_fixed exists: ' + str(os.path.exists(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex')))

open(r'C:/EpiPrev/results/section_check.txt','w',encoding='utf-8').write('\n'.join(out))
print('done')
