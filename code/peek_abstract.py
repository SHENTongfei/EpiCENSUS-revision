# -*- coding: utf-8 -*-
t = open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex', encoding='utf-8').read()
i = t.find('begin{abstract}')
print('abstract start context:')
print(repr(t[max(0,i-10):i+250]))
print('\n--- between abstract and Introduction ---')
j = t.find('section{Introduction}')
print(repr(t[i+250:j][:300]))
print('\n--- end{abstract} occurrences ---')
import re
print('count end{abstract}:', len(re.findall(r'end\{abstract\}', t)))
print('count begin{abstract}:', len(re.findall(r'begin\{abstract\}', t)))