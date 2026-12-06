import re
# Get available keys not yet used
with open(r'C:\EpiPrev\manuscript\refs\references.bib', 'r', encoding='utf-8') as f:
    bib = f.read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()
used = set()
for m in re.findall(r'citep\{([^}]+)\}', text):
    for k in m.split(','):
        k = k.strip()
        if k:
            used.add(k)
available = sorted(bib_keys - used)
print(f'Available keys ({len(available)}):')
for k in available:
    print(f'  {k}')
