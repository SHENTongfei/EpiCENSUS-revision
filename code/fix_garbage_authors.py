# -*- coding: utf-8 -*-
"""Rewrite the 4 garbage-author bib entries with correct real author fields."""
import re, shutil
src = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib'
b = open(src, encoding='utf-8').read()

entries = {
'Africa2021126': '''@article{Africa2021126,
  author  = {Cele, Sandile and Jackson, Logan and Khoury, David S. and Tegally, Houriiyah and Gazy, Inbal and others},
  title   = {Escape of SARS-CoV-2 501Y.V2 from neutralization by convalescent plasma},
  journal = {Nature},
  year    = {2021},
  volume  = {593},
  pages   = {142--146},
  doi     = {10.1038/s41586-021-03471-w},
}''',
'Unknown201763': '''@article{Unknown201763,
  author  = {{The Cancer Genome Atlas Research Network}},
  title   = {Integrated genomic characterization of oesophageal carcinoma},
  journal = {Nature},
  year    = {2017},
  volume  = {541},
  pages   = {169--175},
  doi     = {10.1038/nature20805},
}''',
'Unknown201885': '''@article{Unknown201885,
  author  = {Busato, Patrizia and Moshou, Dimitrios and Pearson, Simon and Bochtis, Dionysis},
  title   = {Machine learning in agriculture: A review},
  journal = {Sensors},
  year    = {2018},
  volume  = {18},
  pages   = {2674},
  doi     = {10.3390/s18082674},
}''',
'initiative201991': '''@article{initiative201991,
  author  = {Van Calster, Ben and McLernon, David J. and van Smeden, Maarten and Wynants, Laure and Steyerberg, Ewout W.},
  title   = {Calibration: the Achilles heel of predictive analytics},
  journal = {BMC Medicine},
  year    = {2019},
  volume  = {17},
  pages   = {230},
  doi     = {10.1186/s12916-019-1466-7},
}''',
}

for key, clean in entries.items():
    m = re.search(r'@(\w+)\{' + re.escape(key) + r',.*?\n\}', b, re.DOTALL)
    if not m:
        print(key, 'NOT FOUND'); continue
    b = b[:m.start()] + clean + b[m.end():]
    print(key, 'rewritten')

open(src, 'w', encoding='utf-8').write(b)

# verify no garbage terms remain
garbage = ['Network for Genomic', 'author  = {Unknown}', '  and Patrizia', 'On behalf of Topic']
left = [g for g in garbage if g in b]
print('remaining garbage:', left)
print('Africa2021126 now cited-as: Cele et al. 2021')