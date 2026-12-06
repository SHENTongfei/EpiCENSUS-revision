# -*- coding: utf-8 -*-
import re, os
cwd = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS'
log_path = cwd + r'\main.log'
if not os.path.exists(log_path):
    print('NO LOG')
else:
    log = open(log_path, encoding='utf-8', errors='replace').read()
    # first errors
    errs = [l for l in log.split('\n') if re.search(r'(! |Error|Emergency|not found|No such|cannot)', l, re.IGNORECASE)]
    print('error-ish lines:', len(errs))
    for e in errs[:20]:
        print('  ', e.strip()[:140])
    # last 30 lines
    lines = log.split('\n')
    print('\n=== last 25 lines ===')
    for l in lines[-25:]:
        print(' ', l.strip()[:140])