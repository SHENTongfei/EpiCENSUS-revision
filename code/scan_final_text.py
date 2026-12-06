# -*- coding: utf-8 -*-
txt = open(r'C:\EpiPrev\code\pages\all.txt', encoding='utf-8', errors='replace').read()
print('contains "??":', '??' in txt)
print('contains "8 exceptions":', '8 exceptions' in txt)
print('contains "JournalUncertain":', 'JournalUncertain' in txt)
print('contains "Figure ?":', 'Figure ?' in txt)
# caption sanity: each Figure N appears exactly once as caption
import re
for n in '12345678':
    c = len(re.findall(r'Figure ' + n + r'\.', txt))
    print(f'  Figure {n}. caption occurrences: {c}')
for n in '12345':
    c = len(re.findall(r'Table ' + n + r'\.', txt))
    print(f'  Table {n}. caption occurrences: {c}')