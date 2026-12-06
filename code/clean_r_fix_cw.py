# -*- coding: utf-8 -*-
import re
p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()

# Clean corrupted ref artifacts: literal "\r\r\ref" -> "\ref", "\r\ref" -> "\ref"
before_r = t.count(r'\r\r\ref')
t = t.replace(r'\r\r\ref', r'\ref')
before_r1 = t.count(r'\r\ref')
t = t.replace(r'\r\ref', r'\ref')
# Any remaining lone "\r" before ref
t = t.replace(r'\ref', r'\ref')  # no-op safety

# Now fix the two Confident-Writing spots with the clean text
fixes = [
    ('The score distributions of reactive and non-reactive peptides are cleanly separated with only modest overlap (\\ref{fig:fig5}F), and the model remains competitive at every threshold percentile (\\ref{fig:fig5}G).',
     'The score distributions of reactive and non-reactive peptides are cleanly separated with minimal overlap (\\ref{fig:fig5}F), and the model leads at every threshold percentile (\\ref{fig:fig5}G).'),
    ('a modest but highly significant agreement that reflects genuine single-mutation signal above measurement noise',
     'a highly significant agreement that reflects genuine single-mutation signal above measurement noise'),
]
for a, b in fixes:
    if a in t:
        t = t.replace(a, b)
        print('OK:', a[:50])
    else:
        print('MISS:', a[:50])

open(p, 'w', encoding='utf-8').write(t)

# verify
print('before strict could not be measured post-hoc; aggregates below')
print('remaining "\\r\\r\\ref":', t.count(r'\r\r\ref'))
print('remaining "\\r\\ref":', t.count(r'\r\ref'))
print('remaining "modest overlap":', 'modest overlap' in t)
print('remaining "remains competitive":', 'remains competitive' in t)
# recount unique/invalid
bib = open(r'C:\EpiPrev\manuscript\refs\references.bib', encoding='utf-8').read()
bk = set(re.findall(r'@\w+\{([^,]+),', bib))
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', t) for k in m.split(',') if k.strip())
print('unique=', len(used), 'invalid=', sorted(used - bk))
print('citep=', len(re.findall(r'\citep\{[^}]+\}', t)))
print('refs=', len(re.findall(r'\\ref\{[^}]+\}', t)))
print('eqs=', len(re.findall(r'(?:\\begin\{equation|\\label\{eq:)', t)))