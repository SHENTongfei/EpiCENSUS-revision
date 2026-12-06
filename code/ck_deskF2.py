# -*- coding: utf-8 -*-
import os, re
desk = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS'
pdf = os.path.join(desk, 'main.pdf')
print('main.pdf exists:', os.path.exists(pdf))
if os.path.exists(pdf):
    print('size MB:', round(os.path.getsize(pdf)/1e6, 2))
    print('mtime:', os.path.getmtime(pdf))
# check which F logs exist and their status
for lg in ['deskF1','deskF2','deskF3','deskF4']:
    p = r'C:\EpiPrev\code\\' + lg + '.log'
    if os.path.exists(p):
        t = open(p, encoding='utf-8', errors='replace').read()
        pages = re.findall(r'Output written on \S+ \((\d+) page', t)
        errs = len([l for l in t.split('\n') if re.search(r'(! |Emergency)', l)])
        print(f'{lg}: pages={pages} errors={errs}')
    else:
        print(f'{lg}: NO LOG')