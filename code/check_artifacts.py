# -*- coding: utf-8 -*-
import re
p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()

issues = {
    'double comma ",,"': t.count(',,'),
    'comma-space-comma ", ,"': t.count(', ,'),
    'comma then period ", ."': t.count(', .'),
    'comma then close ",)"': t.count(',)'),
    '. . ":  "': t.count(',, '),
    'em dash char': t.count('\u2014'),
}
for k, v in issues.items():
    if v > 0:
        print(f'WARN {k}: {v}')
        # show context
        i = t.find(',,')
        if i >= 0: print('  ctx:', repr(t[max(0,i-40):i+40]))
print('scan done')

# Verify document structure intact
for marker in ['\\begin{abstract}', '\\end{abstract}', '\\section{Introduction}',
               '\\section{Results}', '\\section{Discussion}', '\\section{Materials and methods}',
               '\\section{Conclusion}', '\\section*{Conflict of interest}', '\\section*{Funding}']:
    print('HAS' if marker in t else 'MISSING', marker)