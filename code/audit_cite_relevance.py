# -*- coding: utf-8 -*-
"""Citation relevance audit: locate suspicious off-domain keys in citep groups."""
import re
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()

# known off-domain keys (harvested from bib titles) + their actual topic
OFF = {
    'Aghanim202072': 'Planck cosmology',
    'Long2020116': 'SARS-CoV-2 RBD structure',
    'Long2020117': 'SARS-CoV-2 clinical',
    'Guo2020120': 'COVID clinical',
    'Biau201682': 'RF in remote sensing (borderline-ML)',
    'Cutler200781': 'RF review (usable-ML)',
    'Strobl200783': 'RF varimp (usable-ML)',
    'Strobl200884': 'RF varimp (usable-ML)',
    'Pal200586': '?',
    'Jan202369': '?',
    'Deng2023107': '?',
    'Shorten201973': 'data augmentation',
    'Merchant2023103': 'PLM knowledgebase',
    'Yadegar2024131': 'bacteriophage',
    'Temmam2022128': 'viral metagenomics',
    'Virtanen202071': 'SciPy (uncited?)',
    'Walt201478': 'scikit-image (uncited?)',
    'Johnson201987': '?',
    'Bateman2024102': 'InterPro',
}
# resolve '?' titles
for k in list(OFF):
    if OFF[k] == '?':
        m = re.search(r'@\w+\{' + re.escape(k) + r',(.*?)\n\}', bib, re.DOTALL)
        if m:
            t = re.search(r'title\s*=\s*\{([^}]{0,70})', m.group(1))
            OFF[k] = t.group(1) if t else '?'

for k, topic in OFF.items():
    n = main.count(k)
    if n == 0:
        print(f'{k} [{topic}]: UNCITED')
        continue
    print(f'{k} [{topic}]: {n}x')
    for m in re.finditer(r'citep\{([^}]*\b' + re.escape(k) + r'\b[^}]*)\}', main):
        grp = m.group(1)
        ctx = main[max(0, m.start()-110):m.start()+30].replace('\n', ' ')
        print(f'   group({len(grp.split(","))}): ...{ctx[-100:]}')