import re
# Load bib keys
with open(r'C:\EpiPrev\manuscript\refs\references.bib', 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

# Load body
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()

# Get all used keys
used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)

print(f'Bib keys: {len(bib_keys)}')
print(f'Used keys: {len(used)}')
invalid = used - bib_keys
print(f'Invalid keys (not in bib): {len(invalid)}')
if invalid:
    for k in sorted(invalid):
        print(f'  INVALID: {k}')
else:
    print('All keys valid!')

# Count by section
sections = re.split(r'(?=section\{)', text)
for s in sections:
    m = re.search(r'section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        nc = len(re.findall(r'citep\{[^}]+\}', s))
        nr = len(re.findall(r'ref\{[^}]+\}', s))
        print(f'  {name}: citep={nc}, ref={nr}')

# Check equations
eqs = len(re.findall(r'begin\{equation\}', text))
print(f'Equations: {eqs}')

# Check unconverted
unc = re.findall(r'\([A-Z][a-zA-Z][a-zA-Z\s\.]+,\s*\d{4}\)', text)
unc = [u for u in set(unc) if 'citep' not in u]
if unc:
    print(f'Remaining unconverted ({len(unc)}):')
    for u in unc[:10]:
        print(f'  {u!r}')
else:
    print('No unconverted citations')
