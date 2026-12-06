# -*- coding: utf-8 -*-
import re, os
log = open(r'C:\EpiPrev\code\desk3d.log', encoding='utf-8', errors='replace').read()
errs = [l.strip()[:140] for l in log.split('\n') if re.search(r'(! |Error|Emergency|not found|cannot)', l, re.IGNORECASE)]
seen = set(); 
print('uniq error-ish:', len(set(errs)))
for e in errs:
    if e not in seen:
        seen.add(e); print(' ', e)
pages = re.findall(r'Output written on \S+ \((\d+) page', log)
print('pages:', pages)
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\main.pdf'
print('PDF:', os.path.exists(pdf), round(os.path.getsize(pdf)/1e6,2) if os.path.exists(pdf) else '')