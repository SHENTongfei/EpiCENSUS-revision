# -*- coding: utf-8 -*-
import re
tabs = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex', encoding='utf-8').read()
# all labels and captions
for m in re.finditer(r'\\label\{(tab:[^}]*)\}', tabs):
    lab = m.group(1)
    # find preceding caption
    pre = tabs[:m.start()]
    cap = re.findall(r'\\caption\{([^}]{0,70})', pre)
    print(lab, '=> caption:', cap[-1] if cap else '?')
# how many table envs
print('table envs:', len(re.findall(r'\\begin\{table', tabs)))
print('total lines:', len(tabs.split('\n')))
# does body reference tab:1..4?
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\main.tex', encoding='utf-8').read()
print('body refs tab:1/2/3/4/5 counts:', [main.count(f'tab:{i}') for i in [1,2,3,4,5]])