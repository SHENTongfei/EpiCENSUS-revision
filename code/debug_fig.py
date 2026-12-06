# -*- coding: utf-8 -*-
import re
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex','r',encoding='utf-8') as f:
    body = f.read()

# Check Figure ref format
matches = [(m.start(), body[max(0,m.start()-20):m.end()+20]) for m in re.finditer(r'Figure\s+\d+', body)]
with open(r'C:\EpiPrev\code\debug_fig.txt','w',encoding='utf-8') as f:
    f.write(f'Total Figure refs: {len(matches)}\n')
    for pos, ctx in matches[:10]:
        f.write(f'pos={pos}: ...{ctx!r}...\n')

# Check citep calls
citeps = re.findall(r'\\citep\{[^}]+\}', body)
with open(r'C:\EpiPrev\code\debug_fig.txt','a',encoding='utf-8') as f:
    f.write(f'Total \\citep: {len(citeps)}\n')
    for c in citeps[:15]:
        f.write(repr(c) + '\n')

# Check the actual text around first Figure reference
for m in re.finditer(r'Figure\s+\d+', body):
    pos = m.start()
    chunk = body[max(0,pos-50):pos+50]
    with open(r'C:\EpiPrev\code\debug_fig.txt','a',encoding='utf-8') as f:
        f.write(f'FIGURE CONTEXT: {chunk!r}\n')
    break

print('debug done')
