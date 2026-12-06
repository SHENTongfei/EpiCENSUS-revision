# -*- coding: utf-8 -*-
import re
p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()
print('carriage-return count:', t.count('\r'))
i = t.find('remains competitive')
print('ctx:', repr(t[max(0,i-90):i+70]))
j = t.find('modest overlap')
print('ctx2:', repr(t[max(0,j-60):j+50]))