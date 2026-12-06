# -*- coding: utf-8 -*-
import subprocess, os
from PIL import Image
d = r'C:\EpiPrev\code\pages'
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
subprocess.run(['pdftoppm', '-png', '-r', '100', '-f', '20', '-l', '20', pdf, os.path.join(d, 'fin')], check=True)
f = [x for x in os.listdir(d) if x.startswith('fin') and x.endswith('.png')][0]
im = Image.open(os.path.join(d, f))
w, h = im.size
im.crop((0, int(h*0.22), w, int(h*0.85))).save(os.path.join(d, 'fin20.png'))
print('saved', f)
