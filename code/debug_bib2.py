# -*- coding: utf-8 -*-
import re

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()

entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)

# Debug: show what the cleaning produces for key entries
for ent_type, key, body in entries:
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if am:
        author_raw = am.group(1).split(' and ')[0].strip()
        # Strip LaTeX accent commands
        author_stripped = re.sub(r'\\[a-zA-Z]+', '', author_raw)
        # Remove non-alpha
        author_clean = re.sub(r'[^a-zA-Z]', '', author_stripped).lower()
        ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
        if ym:
            year = ym.group(1)
            if key in ['J2015114', 'Larman2011130', 'CliffordJoakim202219', 'Kapoor2023leakage',
                       'Elnaggar2021101', 'LinZeming202396', 'Vaswani201701', 'Breiman200168']:
                print(f'KEY={key}, RAW={author_raw!r}, STRIPPED={author_stripped!r}, CLEAN={author_clean!r}, YEAR={year}')
