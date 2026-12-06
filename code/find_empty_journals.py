# -*- coding: utf-8 -*-
import re
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
# find all empty journal fields and their entry keys
for m in re.finditer(r'@(\w+)\{([^,]+),', bib):
    key = m.group(2)
    nxt = bib.find('\n@', m.end())
    seg_end = nxt if nxt > 0 else len(bib)
    seg = bib[m.start():seg_end]
    if re.search(r'journal\s*=\s*\{\s*\}', seg):
        # find the head (author/title) for context
        auth = re.search(r'author\s*=\s*\{([^}]{0,40})', seg)
        title = re.search(r'title\s*=\s*\{([^}]{0,60})', seg)
        print(f'EMPTY JOURNAL: {key}')
        print(f'    author: {auth.group(1) if auth else "?"}')
        print(f'    title: {title.group(1) if title else "?"}')