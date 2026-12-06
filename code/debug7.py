# -*- coding: utf-8 -*-
import re
body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex','r',encoding='utf-8').read()

out = []
# Count all citation types
latex_cites = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', body))
narrative = len(re.findall(r'\([A-Z][a-zA-Z]+ et al\., \d{4}\)', body))
print(f'LaTeX cite calls: {latex_cites}')
print(f'Narrative citations: {narrative}')
print(f'Total: {latex_cites + narrative}')

# Check Discussion
ds_start = body.index('\\section{Discussion}')
ds_end = body.index('\\section{Materials')
ds = body[ds_start:ds_end]
latex_ds = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', ds))
narr_ds = len(re.findall(r'\([A-Z][a-zA-Z]+ et al\., \d{4}\)', ds))
out.append(f'Discussion: latex={latex_ds} narrative={narr_ds} total={latex_ds+narr_ds}')

# Check what extra text looks like
idx = ds.find('neural tangent')
if idx >= 0:
    out.append(f'Found neural tangent at pos {idx}')
    out.append(f'Context: {ds[idx-50:idx+200]}')

# Check if narrative citations exist in the extra text
for kw in ['Jacot', 'Evans', 'Churchill', 'Karpievitch', 'Fisher', 'Nelson']:
    if kw in ds:
        # Find context
        ki = ds.find(kw)
        out.append(f'{kw} found at {ki}: {ds[max(0,ki-30):ki+60]}')
    else:
        out.append(f'{kw} NOT found')

# Show all narrative citations in Discussion
narr_cites = re.findall(r'\([A-Z][a-zA-Z]+ et al\., \d{4}\)', ds)
out.append(f'Discussion narrative cites: {len(narr_cites)}')
for n in narr_cites[:20]:
    out.append(f'  {n}')

open(r'C:/EpiPrev/code/debug7.txt','w',encoding='utf-8').write('\n'.join(out))
print('DONE')
