# -*- coding: utf-8 -*-
import re, os
log = open(r'C:\EpiPrev\code\desk_compile1.log', encoding='utf-8', errors='replace').read()
errs = [l for l in log.split('\n') if re.search(r'(! |Error|Emergency|not found|cannot|Undefined control)', l, re.IGNORECASE)]
print('error-ish:', len(errs))
for e in errs[:25]:
    print(' ', e.strip()[:150])
lines = log.split('\n')
print('\n=== last 20 ===')
for l in lines[-20:]:
    print(' ', l.strip()[:150])