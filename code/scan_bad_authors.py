# -*- coding: utf-8 -*-
"""Scan references.bib for garbage/mangled author fields + odd citations rendered in text."""
import re
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()

bad_terms = ['for Genomic', 'Surveillance in South', 'et al.', 'and others', 'Unknown', 'initiative',
             'China', 'WHO', 'Rapid', 'Group', 'Consortium', 'collaboration', 'Collaboration']
print('=== suspicious author fields ===')
for m in re.finditer(r'@(\w+)\{([^,]+),', bib):
    key = m.group(2)
    nxt = bib.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(bib)
    seg = bib[m.start():seg_end]
    am = re.search(r'author\s*=\s*\{([^}]*)\}', seg)
    if am:
        a = am.group(1)
        for term in bad_terms:
            if term.lower() in a.lower():
                print(f'{key}: author = {a[:90]}')
                break

# entries with empty author or missing author field entirely
print('\n=== entries missing author ===')
for m in re.finditer(r'@(\w+)\{([^,]+),', bib):
    key = m.group(2)
    nxt = bib.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(bib)
    seg = bib[m.start():seg_end]
    if not re.search(r'author\s*=\s*\{\S', seg):
        t = re.search(r'title\s*=\s*\{([^}]{0,60})', seg)
        print(f'{key} [{m.group(1)}]: {t.group(1) if t else "?"}')

# find the specific keys cited in the Conclusion around lines with South Africa
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
i = main.find('template for extending surveillance to additional pathogens')
seg = main[i:i+900]
keys = re.findall(r'citep\{([^}]+)\}', seg)
print('\n=== conclusion cite groups ===')
for k in keys[:6]:
    print(' ', k[:120])