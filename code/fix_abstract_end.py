# -*- coding: utf-8 -*-
import re
p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()

# Insert \end{abstract} before the Keywords line
if r'\end{abstract}' not in t:
    k = t.find(r'\noindent\textit{Keywords:}')
    if k < 0:
        k = t.find(r'Keywords:')
    if k >= 0:
        # find the last sentence end before keywords (the abstract body's end)
        t = t[:k] + '\\end{abstract}\n\n' + t[k:]
        print('inserted \\end{abstract} at', k)

open(p, 'w', encoding='utf-8').write(t)

# Verify full structure
print('begin_ab=', len(re.findall(r'\\begin\{abstract\}', t)),
      'end_ab=', len(re.findall(r'\\end\{abstract\}', t)))
for m in ['\\begin{abstract}','\\end{abstract}','\\section{Introduction}','\\section{Results}',
          '\\section{Discussion}','\\section{Materials and methods}','\\section{Conclusion}',
          '\\section*{Conflict of interest}','\\section*{Author contributions}','\\section*{Funding}']:
    print('OK' if m in t else 'MISS', m)
# citations
bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', t) for k in m.split(',') if k.strip())
print('unique=', len(used), 'invalid=', sorted(used-bk))
print('citep=', len(re.findall(re.escape('\\citep{') + '[^}]+' + re.escape('}'), t)))
print('ref=', len(re.findall(r'\\ref\{[^}]+\}', t)))