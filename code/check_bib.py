# -*- coding: utf-8 -*-
import re, sys

bib = open(r'C:/EpiPrev/manuscript/refs/references.bib', 'r', encoding='utf-8').read()
keys = re.findall(r'@\w+\{([a-zA-Z0-9_,\-]+)', bib)
print(f'Total keys in bib: {len(keys)}')

# Check specific potential keys for discussion expansion
potential = [
    'Starr2021','Neher2015','Hadfield2018','Petrova2018','Greaney2021',
    'Robbiani2020','Gaebler2021','Wang2021','Pinto2020','Smatti2018',
    'Marsico2017','Forte2020','Lu2020','Shereen2020','Chen2018',
    'Africa2021','Faria2021','Fontanet2021','Kairouz2020','Toubiana2020',
    'ahin2020','Woodruff2020','Sterlin2020','Vatti2017','To2020',
    'Long2020','Zhao2020','Guo2020','Li2021','Planas2021',
    'Cao2022','Hassija2023','Melamed2013','Romero2015','Rubin2017',
    'Samek2021','Bedford2014','DoudMichael2016','Lee2018','Mostafa2018',
    'Peacock2024','Crotty2015','Pollard2021','Vaccine2020',
    'Szklarczyk2022','DallaTorre2024','Brandes2022','HeKaiming2016',
    'Senior2020','Consiglio2020','Whittaker2020',
]
missing = []
for k in potential:
    found = any(k.lower() in key.lower() for key in keys)
    if not found:
        missing.append(k)
if missing:
    print('MISSING keys:', missing[:20])
else:
    print('All potential keys exist in bib')

# Show some keys for reference
print('Sample keys:', keys[:15])

# Check for useful keywords in key names
for kw in ['virscan','seroprevalence','epitope','vaccine','immune','antibody','hl a','presentation','mhc','dms','alanine','phage','serology','screen','population','sars','coronavirus','flu','hemagglutinin','neutralization','titer','antigenic','mapping','prevalence','reactivit','peptide']:
    matches = [k for k in keys if kw in k.lower()]
    if matches:
        print(f'{kw}: {matches[:5]}')
