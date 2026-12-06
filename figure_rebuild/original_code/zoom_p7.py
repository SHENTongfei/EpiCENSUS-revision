# -*- coding: utf-8 -*-
import subprocess, os
from PIL import Image
d = r'C:\EpiPrev\code\pages'
os.makedirs(d, exist_ok=True)
pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
subprocess.run(['pdftoppm', '-png', '-r', '150', '-f', '7', '-l', '7', pdf, os.path.join(d, 'hi')], check=True)
# find the generated file
cands = [f for f in os.listdir(d) if f.startswith('hi-')]
print('rendered:', cands)
if cands:
    im = Image.open(os.path.join(d, cands[0]))
    w, h = im.size
    crop = im.crop((0, int(h*0.52), w, h))
    crop.save(os.path.join(d, 'zoom_p7.png'))
    print('zoom saved', crop.size)