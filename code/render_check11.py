# -*- coding: utf-8 -*-
import subprocess, os
from PIL import Image
d = r'C:\EpiPrev\code\pages'
for f in os.listdir(d):
    if f.startswith('pg-') or f.startswith('fin') or f.startswith('z19') or f.startswith('hi') or f.startswith('v-'):
        os.remove(os.path.join(d, f))
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
subprocess.run(['pdftoppm', '-png', '-r', '100', '-f', '11', '-l', '11', pdf, os.path.join(d, 'chk')], check=True)
f = [x for x in os.listdir(d) if x.startswith('chk')][0]
im = Image.open(os.path.join(d, f))
w, h = im.size
im.crop((0, int(h*0.42), w, int(h*0.75))).save(os.path.join(d, 'chk11.png'))
print('saved')
