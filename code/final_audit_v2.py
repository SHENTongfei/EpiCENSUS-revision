# -*- coding: utf-8 -*-
import re, os

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex','r',encoding='utf-8').read()
out = []

# Find ALL section headings
for m in re.finditer(r'\\section(\*?)\{([^}]+)\}', body):
    out.append('  [%s] %s' % ('*' if m.group(1) else ' ', m.group(2)))

# Check specific strings
for s in ['Conclusion', 'Materials and methods', 'Results', 'Discussion', 'Introduction']:
    idx = body.find('\\section{' + s + '}')
    idx2 = body.find('\\section*{' + s + '}')
    out.append('%s: section=%d star=%d' % (s, idx, idx2))

# Check word count
words = len(body.split())
out.append('Word count: %d' % words)

# Check formula count
formulas = re.findall(r'\\begin\{(equation|align)\}', body)
out.append('Formulas: %d' % len(formulas))

# Check ref count
refs = re.findall(r'\\ref\{([^}]+)\}', body)
out.append('Refs: %d' % len(refs))

# Check cite count
cites = re.findall(r'\\cite(?:p)?\{[^}]+\}', body)
out.append('Cite calls: %d' % len(cites))

# Unique keys
all_keys = set()
for m in re.finditer(r'\\cite(?:p)?\{([^}]+)\}', body):
    for k in m.group(1).split(','):
        k = k.strip()
        if k: all_keys.add(k)
out.append('Unique keys: %d' % len(all_keys))

open(r'C:/EpiPrev/results/audit_final.txt','w',encoding='utf-8').write('\n'.join(out))
print('done')
