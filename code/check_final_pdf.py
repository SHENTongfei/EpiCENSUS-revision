# -*- coding: utf-8 -*-
import re, os
for lg in ['pdf_final1.log', 'pdf_final2.log']:
    t = open(r'C:\EpiPrev\code\\' + lg, encoding='utf-8', errors='replace').read()
    undef = [l.strip()[:110] for l in t.split('\n') if 'Citation' in l and 'undefined' in l.lower()]
    print(f'=== {lg}: undefined citations = {len(undef)}')
    for u in undef[:5]:
        print('   ', u)
    pages = re.findall(r'Output written on \S+ \((\d+) page', t)
    print('   pages:', pages)
print('PDF exists:', os.path.exists(r'C:\EpiPrev\manuscript\final_paper\main.pdf'))
print('PDF size MB:', round(os.path.getsize(r'C:\EpiPrev\manuscript\final_paper\main.pdf')/1e6,2))