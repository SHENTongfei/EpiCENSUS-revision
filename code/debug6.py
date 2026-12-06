# -*- coding: utf-8 -*-
body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex','r',encoding='utf-8').read()
import re

out = []

# Find where extra text is
for kw in ['neural tangent', 'Wolynes', 'Avsec']:
    idx = body.find(kw)
    if idx >= 0:
        for name, start, end in [
            ('Intro', '\\section{Introduction}', '\\section{Results}'),
            ('Results', '\\section{Results}', '\\section{Discussion}'),
            ('Discussion', '\\section{Discussion}', '\\section{Materials'),
            ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
            ('Conclusion', '\\section{Conclusion}', None),
        ]:
            si = body.index(start)
            ei = body.index(end) if end else len(body)
            if si <= idx < ei:
                out.append(f'{kw}: in {name} at pos {idx}')
                break

# Count per section
for name, start, end in [
    ('Intro', '\\section{Introduction}', '\\section{Results}'),
    ('Results', '\\section{Results}', '\\section{Discussion}'),
    ('Discussion', '\\section{Discussion}', '\\section{Materials'),
    ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
    ('Conclusion', '\\section{Conclusion}', None),
]:
    si = body.index(start)
    ei = body.index(end) if end else len(body)
    n = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', body[si:ei]))
    out.append(f'{name}: {n} cites')

# Check Discussion content around geometry.
ds_start = body.index('\\section{Discussion}')
ds_end = body.index('\\section{Materials')
ds = body[ds_start:ds_end]
idx = ds.find('geometry.')
if idx >= 0:
    out.append(f'Discussion geometry. at pos {idx}')
    out.append(f'Disc after geometry (300 chars): {ds[idx+100:idx+400]}')
else:
    out.append('No geometry. found in Discussion')
    out.append(f'Discussion last 500: {ds[-500:]}')

# Check total
total = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', body))
out.append(f'Total cites: {total}')

open(r'C:/EpiPrev/code/debug6.txt','w',encoding='utf-8').write('\n'.join(out))
print('DONE')
