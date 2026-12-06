# -*- coding: utf-8 -*-
import re
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()

# === Figure captions: are they evaluative? which verbs used ===
caps = re.findall(r'\\caption\{([^}]*)\}', main)
print('=== FIGURE CAPTION VERBS ===')
evaluative_verbs = ['verif', 'confirms', 'corroborat', 'highlight', 'establishes', 'proves',
                    'reflects', 'demonstrat', 'shows', 'show', 'reveals', 'indicat']
for i, c in enumerate(caps[:10], 1):
    low = c.lower()
    verbs = [v for v in ['verif','confirm','corroborat','highlight','establish','prov','reflects','demonstrat','show','reveal','indicate'] if v in low]
    first = re.sub(r'\\textbf\{([^}]*)\}', r'\1', c)[:90]
    print(f'  Fig{i}: verbs={verbs}')
    print(f'      starts: {first}')

# === bib: the 3 warning entries ===
print('\n=== THE 3 WARNED BIB ENTRIES ===')
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
for key in ['BushmanFrederic2021136','CliffordJoakim202219','ElnaggarAhmed202395']:
    m = re.search(r'@\w+\{' + key + r',(.*?)\n\}', bib, re.DOTALL)
    if m:
        entry = m.group(1)
        print(f'--- {key} ---')
        print('  type:', re.match(r'@(\w+)\{', '@'+key+','+entry).group(0) if False else '@article-type')
        print('  has journal field:', 'journal' in entry)
        print('  has journaltitle:', 'journaltitle' in entry)
        head = entry.strip()[:200].replace('\n',' ')
        print('  head:', head)