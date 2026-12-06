import re
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()
with open(r'C:\EpiPrev\manuscript\refs\references.bib', 'r', encoding='utf-8') as f:
    bib = f.read()

bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)

invalid = used - bib_keys
print(f'Total citep: {len(re.findall(r\"citep\{[^}]+\}', text))}')
print(f'Unique keys: {len(used)}')
print(f'Invalid: {len(invalid)}')
if invalid:
    for k in sorted(invalid):
        print(f'  INVALID: {k}')
else:
    print('ALL VALID!')

# By section
sections = re.split(r'(?=section\{)', text)
for s in sections:
    m = re.search(r'section\{([^}]+)\}', s)
    if m:
        nc = len(re.findall(r'citep\{[^}]+\}', s))
        if nc > 0:
            print(f'  {m.group(1)}: {nc}')
