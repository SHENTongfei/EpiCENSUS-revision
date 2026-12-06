# -*- coding: utf-8 -*-
import subprocess, os
from PIL import Image
d = r'C:\EpiPrev\code\pages'
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
subprocess.run(['pdftoppm', '-png', '-r', '150', '-f', '19', '-l', '19', pdf, os.path.join(d, 'z19')], check=True)
f = [x for x in os.listdir(d) if x.startswith('z19')][0]
im = Image.open(os.path.join(d, f))
w, h = im.size
im.crop((0, int(h*0.42), w, int(h*0.62))).save(os.path.join(d, 'z19_crop.png'))
print('saved')

# check bib years for Pollard
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
import re
for k in ['Pollard2021vaccinology','Pardi201854','Vaccine2020correlates']:
    m = re.search(r'@\w+\{' + re.escape(k) + r',(.*?)\n\}', bib, re.DOTALL)
    if m:
        e = m.group(1)
        a = re.search(r'author\s*=\s*\{([^}]{0,60})', e)
        y = re.search(r'year\s*=\s*\{([^}]*)\}', e)
        t = re.search(r'title\s*=\s*\{([^}]{0,50})', e)
        print(f'{k}: {a.group(1) if a else "?"} | year={y.group(1) if y else "?"} | {t.group(1) if t else ""}')