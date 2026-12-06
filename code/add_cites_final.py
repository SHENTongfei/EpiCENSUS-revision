# -*- coding: utf-8 -*-
import re
p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()

edits = [
    ('makes calibration cheap and safe.',
     'makes calibration cheap and safe \\citep{Guo2017calib,Ash2020warm}.'),
    ('and other antigens \\citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111,Starr201609,Bedford201436,Dou201810,Lee201817,Mostafa201814,Peacock202412,Alexandrov202040,Tommaso2021141}.',
     'and other antigens \\citep{Fowler201407,DoudMichael201604,Starr202005,Greaney202111,Starr201609,Bedford201436,Dou201810,Lee201817,Mostafa201814,Peacock202412,Alexandrov202040,Tommaso2021141,Smith2004antigenic}.'),
    ('scalable immune monitoring across diverse populations \\citep{Erbelding201852,Pardi201854,Vatti201755,Crotty2015tfh,Pollard2021vaccinology}.',
     'scalable immune monitoring across diverse populations \\citep{Erbelding201852,Pardi201854,Vatti201755,Crotty2015tfh,Pollard2021vaccinology,Poh202037,Planas202142}.'),
    ('The humoral immune system writes a chronological record of every viral encounter into the binding preferences of circulating antibodies, and modern peptide-display technologies can read this record at unprecedented scale',
     'The humoral immune system writes a chronological record of every viral encounter into the binding preferences of circulating antibodies, and modern peptide-display technologies can read this record at unprecedented scale'),
]
# drop the no-op
edits = edits[:-1]

for a, b in edits:
    if a in t:
        t = t.replace(a, b)
        print('OK:', a[:45])
    else:
        print('MISS:', a[:60])

open(p, 'w', encoding='utf-8').write(t)

# verify
bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', t) for k in m.split(',') if k.strip())
print('unique=', len(used), 'invalid=', sorted(used - bk))
print('citep=', len(re.findall(r'\\citep\{[^}]+\}', t)))
print('refs=', len(re.findall(r'\\ref\{[^}]+\}', t)))
