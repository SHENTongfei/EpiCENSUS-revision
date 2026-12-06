# -*- coding: utf-8 -*-
import re
t = open(r'C:\EpiPrev\code\pdf_compile2c.log', encoding='utf-8', errors='replace').read()
errs = [l for l in t.split('\n') if re.search(r'(Error|Emergency stop|Undefined control sequence)', l)]
print('error lines:', len(errs))
for e in errs[:20]:
    print('  ', e.strip()[:130])
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
print('pages:', pages)
print('warnings:', len(re.findall(r'Warning', t)))
# citation-related
citwarn = [l.strip()[:120] for l in t.split('\n') if 'Citation' in l and 'undefined' in l.lower()]
print('undefined citations:', len(citwarn))
for c in citwarn[:10]:
    print('  ', c)
# is there a .pdf file?
import os
print('PDF exists:', os.path.exists(r'C:\EpiPrev\manuscript\final_paper\main.pdf'))
print('PDF size:', os.path.getsize(r'C:\EpiPrev\manuscript\final_paper\main.pdf') if os.path.exists(r'C:\EpiPrev\manuscript\final_paper\main.pdf') else 'n/a')