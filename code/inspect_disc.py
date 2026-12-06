# -*- coding: utf-8 -*-
import re
path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

# Find remaining bare 'ref{tab' without backslash
for m in re.finditer(r'.{5}ref\{tab:?\d?\}.{5}', text):
    print('BARE ref{tab}:', repr(m.group(0)))
print('---')
# count all \ref
print('ref count:', len(re.findall(r'\\ref\{[^}]+\}', text)))
print('bare ref{ count:', len(re.findall(r'(?<!\\)ref\{', text)))

# Show Discussion paragraph starts
ds = text.find(r'\section{Discussion}')
de = text.find(r'\section{Materials and methods}')
disc = text[ds:de]
paras = disc.split('\n\n')
print(f'\nDiscussion has {len(paras)} paragraphs:')
for i, p in enumerate(paras):
    first = re.sub(r'\s+', ' ', p.strip())[:75]
    print(f'  {i}: {first}')
