# -*- coding: utf-8 -*-
import re, sys

bib_path = r'C:\EpiPrev\manuscript\refs\references.bib'
with open(bib_path, 'r', encoding='utf-8') as f:
    bib = f.read()
entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)

last_to_key = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if ym and am:
        year = ym.group(1)
        author_raw = am.group(1).split(' and ')[0].strip()
        if ',' in author_raw:
            last_name = author_raw.split(',')[0].strip()
        else:
            parts = author_raw.split()
            last_name = parts[-1] if parts else author_raw
        last_name_clean = re.sub(r'[^a-zA-Z]', '', last_name).lower()
        last_to_key[(last_name_clean, year)] = key

# Check problematic authors
checks = [
    ('xu', '2015'), ('kirkpatrick', '2017'), ('venturelli', '2019'),
    ('xia', '2020'), ('ahn', '2022'), ('allen', '2019'),
    ('evans', '2023'), ('evci', '2022'), ('horton', '2012'),
    ('lovell', '2003'), ('richardson', '2002'), ('wade', '2010'),
    ('bhoj', '2013'), ('dagan', '2013'), ('kazmin', '2015'),
    ('slifka', '2014'), ('regnault', '1995'), ('east', '2000'),
    ('delucca', '1998'), ('tomlinson', '1992'),
]
with open(r'C:\EpiPrev\code\check_keys.txt', 'w', encoding='utf-8') as f:
    for name, year in checks:
        k = last_to_key.get((name, year))
        f.write(f'{name},{year} -> {k}\n')
    f.write(f'\nTotal keys: {len(last_to_key)}\n')
    # Show all 2015 keys
    f.write('\n2015 keys:\n')
    for (n, y), k in sorted(last_to_key.items()):
        if y == '2015':
            f.write(f'  {n} -> {k}\n')

print('done')
