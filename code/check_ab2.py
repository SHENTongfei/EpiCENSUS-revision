# -*- coding: utf-8 -*-
import re
for p in [r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex',
          r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex']:
    t = open(p, encoding='utf-8').read()
    print(p.split('\\')[-1],
          'begin_ab=', len(re.findall(r'\\begin\{abstract\}', t)),
          'end_ab=', len(re.findall(r'\\end\{abstract\}', t)),
          'keywords=', len(re.findall(r'Keywords:', t)))
    # where does abstract text end relative to keywords
    j = t.find('Keywords:')
    k = t.find('\\section{Introduction}')
    print('  Keywords at', j, 'Intro at', k)