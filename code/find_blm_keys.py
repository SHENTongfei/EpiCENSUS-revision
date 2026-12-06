# -*- coding: utf-8 -*-
import re
bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
pat = r'(ESM|ProtTrans|ProtT5|Ankh|protein language|Evolutionary|ProteinBERT|ProtGPT2)'
for m in re.finditer(r'@(\w+)\{([^,]+),', bib):
    key = m.group(2)
    nxt = bib.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(bib)
    seg = bib[m.start():seg_end]
    title = re.search(r'title\s*=\s*\{([^}]{0,70})', seg)
    journal = re.search(r'journal\s*=\s*\{([^}]{0,40})', seg)
    year = re.search(r'year\s*=\s*\{([^}]{0,10})', seg)
    tl = title.group(1) if title else ''
    if re.search(pat, tl, re.IGNORECASE):
        print(f'{key}: [{m.group(1)}] {tl[:55]} | {journal.group(1) if journal else "-"} {year.group(1) if year else ""}')