# -*- coding: utf-8 -*-
t = open(r'C:\Users\TS\Downloads\EpiCENSUS_tpl\frontiers.tex', encoding='utf-8').read()
print('len', len(t))
for m in ['bibliographystyle', 'bibliography{', 'appendix', 'section*{Conflict',
          'Conflict of interest', 'Contributions', 'Author contributions', 'Funding',
          'Acknowledg', 'Supplementary Material', '\\\\bibliography']:
    print(f'  {m!r}: {t.count(m)}')
# tail: last 2500 chars
print('\n=== TAIL ===')
print(t[-2500:])