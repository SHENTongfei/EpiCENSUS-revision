# -*- coding: utf-8 -*-
import re
p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()
bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', t) for k in m.split(',') if k.strip())
print('unique=', len(used), 'invalid=', sorted(used - bk))
print('citep groups=', len(re.findall(re.escape('\\citep{') + '[^}]+' + re.escape('}'), t)))
print('ref=', len(re.findall(r'\\ref\{[^}]+\}', t)))
print('eqs=', len(re.findall(r'\\begin\{align|\\begin\{equation|\\label\{eq:', t)))
# per-section unique + citep
secs = [('Intro','\\section{Introduction}','\\section{Results}'),
        ('Results','\\section{Results}','\\section{Discussion}'),
        ('Disc','\\section{Discussion}','\\section{Materials and methods}'),
        ('Methods','\\section{Materials and methods}','\\section{Conclusion}'),
        ('Concl','\\section{Conclusion}','\\section*{Conflict of interest}')]
for name, a, b in secs:
    i=t.find(a); j=t.find(b)
    seg = t[i:j] if j>i else t[i:]
    keys=set(k.strip() for m in re.findall(r'citep\{([^}]+)\}',seg) for k in m.split(',') if k.strip())
    ng=len(re.findall(re.escape('\\citep{')+'[^}]+'+re.escape('}'),seg))
    print(f'{name}: {ng} citep groups, {len(keys)} unique')
print('em dash:', t.count('---'))
print('modest words:', len(re.findall(r'\bmodest\b', t)))