# -*- coding: utf-8 -*-
import os, glob
from PIL import Image
d = r'C:\EpiPrev\code\pages'
files = sorted(glob.glob(os.path.join(d, 'pg-*.png')))
print('pages:', len(files))
# 3 per row, 3 rows = 9 per sheet, but vary for clarity: use 2 per row
# Build sheets of ~6 pages
per_sheet = 6
cols = 2
rows = 3
thumb_w = 520
for sheet_i in range(0, len(files), per_sheet):
    batch = files[sheet_i:sheet_i+per_sheet]
    thumbs = []
    for f in batch:
        im = Image.open(f)
        w, h = im.size
        th = int(thumb_w * h / w)
        thumbs.append(im.resize((thumb_w, th), Image.LANCZOS))
    # arrange in grid
    max_h = max(t.size[1] for t in thumbs)
    sheet_w = thumb_w * cols
    sheet_h = max_h * rows + 20*(rows+1)
    sheet = Image.new('RGB', (sheet_w, sheet_h), 'white')
    for i, t in enumerate(thumbs):
        r, c = divmod(i, cols)
        sheet.paste(t, (c*thumb_w, r*(max_h+20)))
    out = os.path.join(r'C:\EpiPrev\code', f'sheet_{sheet_i//per_sheet + 1}.png')
    sheet.save(out)
    print('saved', out, 'size', sheet.size)
