# -*- coding: utf-8 -*-
"""Final verification: compile health + render check pages + ?? refs scan."""
import re, os, shutil, subprocess

t = open(r'C:\EpiPrev\code\d4.log', encoding='utf-8', errors='replace').read()
pages = re.findall(r'Output written on \S+ \((\d+) page', t)
undef = [l.strip()[:100] for l in t.split('\n') if ('Citation' in l and 'undefined' in l.lower()) or 'undefined' in l.lower() and 'reference' in l.lower()]
errs = [l.strip() for l in t.split('\n') if re.search(r'(! |Emergency)', l)]
# also scan for ?? in the log's warnings (LaTeX Warning: Reference ... undefined)
refundef = [l.strip()[:120] for l in t.split('\n') if 'Reference' in l and 'undefined' in l]
print('pages:', pages, '| undef cit:', len(undef), '| errors:', len(errs), '| undef refs:', len(refundef))
for r in refundef[:6]: print('  ', r)
b = open(r'C:\EpiPrev\code\d2.log', encoding='utf-8', errors='replace').read()
warns = [l.strip()[:110] for l in b.split('\n') if 'Warning' in l or 'error' in l.lower()]
print('bibtex warns:', len(warns))

pdf = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.pdf'
shutil.copy(pdf, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\EpiCENSUS_main.pdf')
print('PDF copied:', round(os.path.getsize(pdf)/1e6,2), 'MB')

# Render page 7 again to verify (Table ??) fixed
d = r'C:\EpiPrev\code\pages'
subprocess.run(['pdftoppm', '-png', '-r', '150', '-f', '7', '-l', '8', pdf, os.path.join(d, 'v')], check=True)
from PIL import Image
cands = sorted(f for f in os.listdir(d) if f.startswith('v-'))
print('rendered:', cands)
im = Image.open(os.path.join(d, cands[0]))
w, h = im.size
im.crop((0, int(h*0.5), w, h)).save(os.path.join(d, 'verify_p7.png'))
print('verify crop saved')
