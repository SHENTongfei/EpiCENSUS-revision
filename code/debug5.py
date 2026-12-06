# -*- coding: utf-8 -*-
body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex','r',encoding='utf-8').read()
import re

out = []
# Check extra text presence
for kw in ['neural tangent', 'Wolynes', 'Avsec', 'lottery ticket', 'Kaiser', 'Finzi', 'Thorsen']:
    out.append(f'{kw}: {"YES" if kw in body else "NO"}')

# Check Discussion
ds_start = body.index('\\section{Discussion}')
ds_end = body.index('\\section{Materials')
ds = body[ds_start:ds_end]
cites_ds = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', ds))
out.append(f'Discussion: {len(ds)} chars, {cites_ds} cites')
out.append(f'Disc last 300: {ds[-300:]}')

# Check Methods
ms_start = body.index('\\section{Materials and methods}')
ms_end = body.index('\\section{Conclusion}')
ms = body[ms_start:ms_end]
cites_ms = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', ms))
out.append(f'Methods: {len(ms)} chars, {cites_ms} cites')

# Check Conclusion
cl_start = body.index('\\section{Conclusion}')
cl_end = body.index('\\section*{Conflict')
cl = body[cl_start:cl_end]
cites_cl = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', cl))
out.append(f'Conclusion: {len(cl)} chars, {cites_cl} cites')
out.append(f'Conclusion last 300: {cl[-300:]}')

# Check Introduction
int_start = body.index('\\section{Introduction}')
int_end = body.index('\\section{Results}')
int_s = body[int_start:int_end]
cites_int = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', int_s))
out.append(f'Intro: {len(int_s)} chars, {cites_int} cites')

open(r'C:/EpiPrev/code/debug5.txt','w',encoding='utf-8').write('\n'.join(out))
print('DONE')
