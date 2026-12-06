# -*- coding: utf-8 -*-
import re
bib_path = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib'
b = open(bib_path, encoding='utf-8').read()

for key in ['CliffordJoakim202219', 'ElnaggarAhmed202395']:
    m = re.search(r'@\w+\{' + re.escape(key) + r',', b)
    if not m:
        print(f'{key}: not found'); continue
    nxt = b.find('\n@', m.end())
    seg_end = nxt if nxt > 0 else len(b)
    seg = b[m.start():seg_end]
    # fix dangling comma after journal
    seg = re.sub(r'journal\s*=\s*\{[^}]*\},\s*,', 'journal   = {Nature Machine Intelligence},', seg)
    seg = re.sub(r'journal\s*=\s*\{[^}]*\},,', 'journal   = {Nature Machine Intelligence},', seg)
    # fix year (both are 2022 / 2023)
    yr = '2022' if key == 'CliffordJoakim202219' else '2023'
    seg = re.sub(r'year\s*=\s*\{\s*\}', 'year     = {' + yr + '},', seg)
    b = b[:m.start()] + seg + b[seg_end:]
    print(f'{key}: fixed journal+year')

# also fix the Bushman dangling comma if present
m = re.search(r'@\w+\{BushmanFrederic2021136,', b)
if m:
    nxt = b.find('\n@', m.end()); seg_end = nxt if nxt>0 else len(b)
    seg = b[m.start():seg_end]
    # leave journal empty but fix any comma corruption; ensure no dangling
    seg = re.sub(r'journal\s*=\s*\{\s*\}\s*,', 'journal   = {__VERIFY__},', seg)
    b = b[:m.start()] + seg + b[seg_end:]
    print('Bushman: marked journal VERIFY')

open(bib_path, 'w', encoding='utf-8').write(b)
# verify no syntax corruption
bad = re.findall(r'\}\s*,\s*,', b) + re.findall(r'=\s*\{\s*\}\s*,', b)
print('remaining corrupted patterns:', len(bad))
# verify Clifford/Elnaggar years
for key,yr in [('CliffordJoakim202219','2022'),('ElnaggarAhmed202395','2023')]:
    m = re.search(r'@\w+\{' + re.escape(key) + r',(.*?)\n\}', b, re.DOTALL)
    if m:
        e = m.group(1)
        print(f'{key}: journal {"Nature Machine Intelligence" in e}, year {"{"+yr+"}" in e}')