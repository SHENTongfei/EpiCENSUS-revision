# -*- coding: utf-8 -*-
import re
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()

suspects = ['Unknown201763', 'Unknown201885', 'Africa2021126', 'initiative201991', 'Vaccine2020correlates', 'ahin2020119']
for k in suspects:
    n = main.count(k)
    print(f'{k}: cited {n}x in text')
    if n:
        for m in re.finditer(re.escape(k), main):
            ctx = main[max(0,m.start()-80):m.end()+5].replace('\n',' ')
            print(f'    ...{ctx[-110:]}')
            break

# show full bib entries for the two Unknown + Africa + initiative
for k in ['Unknown201763','Unknown201885','Africa2021126','initiative201991','Vaccine2020correlates']:
    m = re.search(r'@(\w+)\{' + re.escape(k) + r',(.*?)\n\}', bib, re.DOTALL)
    if m:
        print(f'\n--- {k} [{m.group(1)}] ---')
        print(m.group(2).strip()[:400])