import re

with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()

# Total counts
all_cites = re.findall(r'citep\{[^}]+\}', text)
all_refs = re.findall(r'ref\{[^}]+\}', text)
keys = set()
for c in all_cites:
    inner = c.replace('citep{', '').replace('}', '')
    for k in inner.split(','):
        keys.add(k.strip())
eqs = len(re.findall(r'begin\{equation\}', text))

print(f'TOTAL citep: {len(all_cites)}')
print(f'TOTAL ref: {len(all_refs)}')
print(f'UNIQUE keys: {len(keys)}')
print(f'Equations: {eqs}')

# By section
sections = re.split(r'(?=section\{)', text)
for s in sections:
    m = re.search(r'section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        nc = len(re.findall(r'citep\{[^}]+\}', s))
        nr = len(re.findall(r'ref\{[^}]+\}', s))
        print(f'  {name}: citep={nc}, ref={nr}')

# Check unconverted
unc = re.findall(r'\([A-Z][a-zA-Z][a-zA-Z\s\.]+,\s*\d{4}\)', text)
unc = [u for u in set(unc) if 'citep' not in u]
if unc:
    print(f'Remaining unconverted ({len(unc)}):')
    for u in unc[:10]:
        print(f'  {u!r}')
else:
    print('No unconverted citations')
