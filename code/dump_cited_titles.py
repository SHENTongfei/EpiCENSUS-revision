# -*- coding: utf-8 -*-
"""Full relevance audit: dump every cited key with its title for classification."""
import re
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()

used = set()
groups = []
for m in re.finditer(r'citep\{([^}]+)\}', main):
    keys = [k.strip() for k in m.group(1).split(',')]
    groups.append(keys)
    used.update(keys)

info = {}
for m in re.finditer(r'@(\w+)\{([^,]+),', bib):
    key = m.group(2)
    nxt = bib.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(bib)
    seg = bib[m.start():seg_end]
    t = re.search(r'title\s*=\s*\{([^}]{0,80})', seg)
    j = re.search(r'journal\s*=\s*\{([^}]{0,40})', seg)
    info[key] = (t.group(1) if t else '?', j.group(1) if j else '?', m.group(1))

print(f'cited keys: {len(used)}')
for key in sorted(used):
    ti, jo, ty = info.get(key, ('MISSING','?','?'))
    print(f'{key} | {ti[:72]} | {jo[:30]}')