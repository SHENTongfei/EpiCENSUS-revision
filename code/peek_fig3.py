# -*- coding: utf-8 -*-
t = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
ls = t.split('\n')
for i in range(260, 266):
    if i < len(ls):
        print(i+1, ': ', ls[i][:160])
print('\n--- brace balance check for whole caption block ---')
# count braces in fig3 caption
c3 = ls[261]  # line 262
opens = c3.count('{'); closes = c3.count('}')
print('line262 braces {=', opens, '} =', closes, 'net =', opens-closes)