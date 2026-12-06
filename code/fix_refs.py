# -*- coding: utf-8 -*-
import re

with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    body = f.read()

# Fix Figure references - handle subfigure letters like Figure 3F, Figure 4A,D, Figure 7C,L
def fix_figure_ref(m):
    full = m.group(0)
    num = m.group(1)
    letters = m.group(2) or ''
    return rf'\ref{{fig:fig{num}}}' + (letters if letters else '')

body = re.sub(r'\bFigure\s+(\d+)([A-Za-z,]*)\b', fix_figure_ref, body)
body = re.sub(r'\bFig\.\s+(\d+)([A-Za-z,]*)\b', lambda m: rf'\ref{{fig:fig{m.group(1)}}}' + (m.group(2) or ''), body)

# Table refs
body = re.sub(r'\bTable\s+(\d+)\b', r'\ref{tab:\1}', body)
body = re.sub(r'\bEq\.\s+(\d+)\b', r'\ref{eq:\1}', body)

print(f'\\ref calls after fix: {body.count(r"\\ref{")}')

# Now check what's in Discussion
sections = re.split(r'(?=\\section\{)', body)
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        n_cite = s.count(r'\citep{')
        n_ref = s.count(r'\ref{')
        words = len(s.split())
        print(f'{name}: citep={n_cite}, ref={n_ref}, words={words}')

print(f'TOTAL citep={body.count(r"\\citep{")}, ref={body.count(r"\\ref{")}')
