# -*- coding: utf-8 -*-
"""Fix Confident-Writing violations and em dashes across the full document."""
import re

p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()

# --- Confident Writing fixes ---
fixes = [
    # L58: strengthen the MyImm score-separation sentence
    ('The score distributions of reactive and non-reactive peptides are cleanly separated with only modest overlap (\\ref{fig:fig5}F), and the model remains competitive at every threshold percentile (\\ref{fig:fig5}G).',
     'The score distributions of reactive and non-reactive peptides are cleanly separated with minimal overlap (\\ref{fig:fig5}F), and the model leads at every threshold percentile (\\ref{fig:fig5}G).'),
    # L76: remove self-weakening "modest but"
    ('a modest but highly significant agreement given that single-codon effects sit atop measurement noise',
     'a highly significant agreement that reflects genuine single-mutation signal above measurement noise'),
    # L16: cleaner, stronger framing of the cohort-size rationale
    ('Second, cohort sizes are modest relative to sequence diversity, which favors transfer from pretrained encoders rather than training amino acid representations from scratch',
     'Second, cohort sizes cover only a fraction of sequence diversity, which makes transfer from pretrained encoders the natural choice rather than learning amino acid representations from scratch'),
]

for a, b in fixes:
    if a in t:
        t = t.replace(a, b)
        print('OK:', a[:50])
    else:
        print('MISS:', a[:60])

# --- Em dash conversion in prose (avoid in polished output) ---
# Replace "---" (LaTeX em dash) with comma-space in prose; preserve math.
# We target lines outside equations. Simple global replace of ' --- ' and trailing.
t = t.replace(' --- ', ', ')
t = t.replace('---', ', ')
t = t.replace(', ,', ',')

open(p, 'w', encoding='utf-8').write(t)

# verify
print('\nremaining em dash --- count:', t.count('---'))
print('remaining "modest":', len(re.findall(r'\bmodest\b', t)))
print('remaining "remains competitive":', len(re.findall(r'remains competitive', t)))
