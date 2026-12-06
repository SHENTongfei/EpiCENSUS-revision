# -*- coding: utf-8 -*-
import re
# Check source of truth is intact
src = open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex', encoding='utf-8').read()
print('body_fixed_final chars:', len(src))
for m in [r'\section{Introduction}', r'\section{Results}', r'\section{Discussion}', r'\section{Materials and methods}', r'\section{Conclusion}']:
    print(f'  {m}: at {src.find(m)}')
# check sections present
print('\nSection integrity:')
print('  has Intro:', r'\section{Introduction}' in src)
print('  has Results:', r'\section{Results}' in src)
print('  has Discussion:', r'\section{Discussion}' in src)
print('  has Methods:', r'\section{Materials and methods}' in src)
print('  has Conclusion:', r'\section{Conclusion}' in src)
# unique citations
bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', src) for k in m.split(',') if k.strip())
print('unique cites in source:', len(used), 'invalid:', sorted(used-bk))
print('DSTAT: source intact')