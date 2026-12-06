# -*- coding: utf-8 -*-
import re, os
log = open(r'C:\EpiPrev\code\desk_compile2.log', encoding='utf-8', errors='replace').read()
errs = [l for l in log.split('\n') if re.search(r'(! |Error|Emergency|not found|cannot)', l, re.IGNORECASE)]
print('error-ish:', len(errs))
seen = set()
for e in errs:
    s = e.strip()[:130]
    if s not in seen:
        seen.add(s)
        print(' ', s)
pages = re.findall(r'Output written on \S+ \((\d+) page', log)
print('pages:', pages)
print('PDF exists:', os.path.exists(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\main.pdf'))