# -*- coding: utf-8 -*-
import re, os, hashlib

base = r'C:\EpiPrev\manuscript\final_paper'
names = ['body_linked.tex', 'body_fixed.tex', 'body_fixed_humanized.tex', 'body_fixed_polished.tex']
for name in names:
    p = os.path.join(base, name)
    if not os.path.exists(p):
        print(f'{name}: NOT FOUND')
        continue
    with open(p, 'r', encoding='utf-8') as f:
        t = f.read()
    citep = len(re.findall(r'citep\{[^}]+\}', t))
    unique = len(set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', t) for k in m.split(',') if k.strip()))
    h = hashlib.md5(t.encode()).hexdigest()[:8]
    print(f'{name}: citep={citep}, unique={unique}, chars={len(t)}, md5={h}')
    print(f'   starts: {repr(t[:60])}')

# Are body_linked and body_fixed identical?
with open(os.path.join(base, 'body_linked.tex'), encoding='utf-8') as f: bl = f.read()
with open(os.path.join(base, 'body_fixed.tex'), encoding='utf-8') as f: bf = f.read()
print(f'\nbody_linked == body_fixed ? {bl == bf}')
if bl != bf:
    print(f'  body_linked chars: {len(bl)}, body_fixed chars: {len(bf)}')
    # find first diff
    for i,(a,b) in enumerate(zip(bl,bf)):
        if a!=b:
            print(f'  first diff at {i}:')
            print(f'    linked: ...{bl[max(0,i-40):i+40]}...')
            print(f'    fixed:  ...{bf[max(0,i-40):i+40]}...')
            break
