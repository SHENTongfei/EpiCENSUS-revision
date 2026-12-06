# -*- coding: utf-8 -*-
body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex','r',encoding='utf-8').read()

# Find Discussion section
ds_start = body.index('\\section{Discussion}')
ds_end = body.index('\\section{Materials')
ds = body[ds_start:ds_end]
out = []
out.append(f'Discussion section: {len(ds)} chars')
out.append('First 500 chars:')
out.append(ds[:500])
out.append('Last 500 chars:')
out.append(ds[-500:])

# Find Wolynes
idx = body.index('Wolynes')
out.append(f'Wolynes at pos {idx}')
out.append('Context around Wolynes:')
out.append(body[idx-200:idx+300])

# Find discussion cite count
import re
cites_ds = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', ds))
out.append(f'Discussion cites: {cites_ds}')

open(r'C:/EpiPrev/code/debug3.txt','w',encoding='utf-8').write('\n'.join(out))
print('DONE')
