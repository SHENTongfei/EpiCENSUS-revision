# -*- coding: utf-8 -*-
import re, shutil
src_bib = r'C:\EpiPrev\manuscript\refs\references.bib'
b = open(src_bib, encoding='utf-8').read()

# Clean full replacement for the 4 corrupted entries
entries = {
'CliffordJoakim202219': '''@article{CliffordJoakim202219,
  author  = {Clifford, Joakim and Hie, Magnus Haraldson and Nielsen, Morten and Deleuran, Sebastian and Peters, Bjoern and Marcatili, Paolo},
  title   = {BepiPred-3.0: Improved B-cell epitope prediction using protein language models},
  journal = {Nature Machine Intelligence},
  year    = {2022},
  volume  = {4},
  pages   = {969--982},
  doi     = {10.1038/s42256-022-00551-8},
}''',
'ElnaggarAhmed202395': '''@article{ElnaggarAhmed202395,
  author  = {Elnaggar, Ahmed and Essam, Hazem and Salah-Eldin, Wafaa and Moustafa, Walid and Elkerdawy, Mohamed and Rochereau, Charlotte and Rost, Burkhard},
  title   = {Ankh: Optimized protein language model unlocks general-purpose modelling},
  journal = {bioRxiv (preprint)},
  year    = {2023},
  doi     = {10.1101/2023.01.16.524265},
}''',
'Edward200576': '''@book{Edward200576,
  author    = {Rasmussen, Carl Edward and Williams, Christopher K. I.},
  title     = {Gaussian Processes for Machine Learning},
  publisher = {MIT Press},
  address   = {Cambridge, MA},
  year      = {2006},
}''',
'BushmanFrederic2021136': '''@article{BushmanFrederic2021136,
  author  = {Liang, Guanxiang and Bushman, Frederic D.},
  title   = {The human virome: assembly, composition and host interactions},
  journal = {Nature Reviews Microbiology},
  year    = {2021},
  volume  = {19},
  number  = {8},
  pages   = {514--527},
  doi     = {10.1038/s41579-021-00536-5},
}''',
}

for key, clean in entries.items():
    # find the whole entry: @type{key, ... \n}
    m = re.search(r'@\w+\{' + re.escape(key) + r',.*?\n\}', b, re.DOTALL)
    if not m:
        print(f'{key}: NOT FOUND'); continue
    b = b[:m.start()] + clean + b[m.end():]
    print(f'{key}: replaced cleanly')

open(src_bib, 'w', encoding='utf-8').write(b)
shutil.copy(src_bib, r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib')
print('\nsynced')

# Verify: no double commas, no empty journal/year in @article
dc = re.findall(r'\}\s*,\s*,', b)
print('double commas:', len(dc))
for m in re.finditer(r'@article\{([^,]+),', b):
    key = m.group(1)
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    if re.search(r'journal\s*=\s*\{\s*\}', seg) or re.search(r'year\s*=\s*\{\s*\}', seg):
        print(f'  STILL empty journal/year: {key}')
# verify these 4
for k in entries:
    m = re.search(r'@(\w+)\{' + re.escape(k) + r',(.*?)\n\}', b, re.DOTALL)
    if m:
        e = m.group(2)
        j = re.search(r'(journal|publisher)\s*=\s*\{([^}]*)\}', e)
        y = re.search(r'year\s*=\s*\{([^}]*)\}', e)
        print(f'  {k}: {m.group(1)} | {j.group(1) if j else "-"}={j.group(2) if j else "-"} | year={y.group(1) if y else "-"}')