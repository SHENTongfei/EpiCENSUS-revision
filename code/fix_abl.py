# -*- coding: utf-8 -*-
import re
tabs_path = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex'
t = open(tabs_path, encoding='utf-8').read()

# check captions for stray unescaped &
for m in re.finditer(r'\\caption\{(.*?)\}\n', t, re.DOTALL):
    cap = m.group(1)
    # count & that are not inside math
    amp = cap.count('&')
    if amp:
        print('caption has &:', amp, '::', cap[:80])
print('caption check done')

# fix ablations column spec lrcc -> lrc
before = t.count('\\begin{tabular}{lrcc}')
t = t.replace('\\begin{tabular}{lrcc}', '\\begin{tabular}{lrc}')
print('ablations spec fixed:', before, '->', t.count('\\begin{tabular}{lrc}'))

open(tabs_path, 'w', encoding='utf-8').write(t)
print('saved tables.tex')