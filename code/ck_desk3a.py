# -*- coding: utf-8 -*-
import re
log = open(r'C:\EpiPrev\code\desk3a.log', encoding='utf-8', errors='replace').read()
errs = [l.strip()[:140] for l in log.split('\n') if re.search(r'(! |Error|Emergency|not found|cannot|Extra alignment)', l, re.IGNORECASE)]
seen = set()
for e in errs:
    if e not in seen:
        seen.add(e); print(' ', e)
print('\ntotal error-ish lines:', len(errs))
# last 15 lines
ls = log.split('\n')
print('\n=== last 15 ===')
for l in ls[-15:]:
    print(' ', l.strip()[:140])