# -*- coding: utf-8 -*-
import re, shutil

src_bib = r'C:\EpiPrev\manuscript\refs\references.bib'
b = open(src_bib, encoding='utf-8').read()

def replace_entry(b, key, new_entry):
    m = re.search(r'@\w+\{' + re.escape(key) + r',(.*?)\n\}', b, re.DOTALL)
    if not m:
        print(f'{key}: NOT FOUND'); return b
    start = m.start(); end = m.end()
    # preserve the '@type{key,' opening line prefix shift is fine
    b = b[:start] + new_entry + b[end:]
    return b

# ---- Bushman -> Liang & Bushman Nat Rev Microbiol 2021 ----
bushman_new = '''@article{BushmanFrederic2021136,
  author  = {Liang, Guanxiang and Bushman, Frederic D.},
  title   = {The human virome: assembly, composition and host interactions},
  journal = {Nature Reviews Microbiology},
  year    = {2021},
  volume  = {19},
  number  = {8},
  pages   = {514--527},
  doi     = {10.1038/s41579-021-00536-5},
}'''
b = replace_entry(b, 'BushmanFrederic2021136', bushman_new)
print('Bushman replaced with Liang & Bushman Nat Rev Microbiol 2021')

# ---- Ankh -> preprint (correct the wrong NMI assumption) ----
m = re.search(r'@(\w+)\{ElnaggarAhmed202395,', b)
if m:
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    # set journal to bioRxiv preprint and note
    seg2 = seg
    if re.search(r'journal\s*=\s*\{[^}]*\}', seg2):
        seg2 = re.sub(r'journal\s*=\s*\{[^}]*\}', 'journal = {bioRxiv (preprint)},', seg2, count=1)
    else:
        seg2 = seg2.replace('year', 'journal = {bioRxiv (preprint)},\n  year', 1)
    b = b[:m.start()] + seg2 + b[seg_end:]
    print('Ankh journal set to bioRxiv (preprint)')

# ---- Edward200576 -> @book MIT Press ----
m = re.search(r'@\w+\{Edward200576,', b)
if m:
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    seg2 = seg.replace('@article{Edward200576,', '@book{Edward200576,', 1)
    if re.search(r'journal\s*=\s*\{[^}]*\}', seg2):
        seg2 = re.sub(r'journal\s*=\s*\{[^}]*\}', 'publisher = {MIT Press},', seg2, count=1)
    b = b[:m.start()] + seg2 + b[seg_end:]
    print('Edward converted to @book MIT Press')

open(src_bib, 'w', encoding='utf-8').write(b)
# sync to frontiers
shutil.copy(src_bib, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib')
print('synced references.bib to frontiers/')

# verify
bk = set(re.findall(r'@\w+\{([^,]+),', b))
for k in ['BushmanFrederic2021136','ElnaggarAhmed202395','Edward200576','CliffordJoakim202219']:
    m = re.search(r'@(\w+)\{' + re.escape(k) + r',(.*?)\n\}', b, re.DOTALL)
    if m:
        e = m.group(2)
        j = re.search(r'journal\s*=\s*\{([^}]*)\}', e)
        pub = re.search(r'publisher\s*=\s*\{([^}]*)\}', e)
        print(f'  {k}: type={m.group(1)}, journal/publisher={j.group(1) if j else pub.group(1) if pub else "??"}')