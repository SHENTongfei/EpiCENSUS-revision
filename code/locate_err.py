# -*- coding: utf-8 -*-
import re
log = open(r'C:\EpiPrev\code\desk_compile2.log', encoding='utf-8', errors='replace').read()
lines = log.split('\n')
# find the first "Extra alignment" and surrounding context
for i, l in enumerate(lines):
    if 'Extra alignment tab' in l:
        print('=== first Extra alignment at log line', i)
        for j in range(max(0,i-3), i+8):
            print(f'  {lines[j][:120]}')
        break
# Also show any "l.NN" references near table errors
print('\n=== overfull/underfull or alignment line refs ===')
for i, l in enumerate(lines):
    if re.search(r'l\.\d+', l) and ('alignment' in l.lower() or '\\cr' in l or 'Missing' in l):
        print(f'  {i}: {l.strip()[:120]}')
        break