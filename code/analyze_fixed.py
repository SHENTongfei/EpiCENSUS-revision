# -*- coding: utf-8 -*-
import re
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex','r',encoding='utf-8') as f:
    body = f.read()

# Count per section
sections = re.split(r'(?=\\section\{)', body)
for s in sections:
    m = re.search(r'\\section\{([^}]+)\}', s)
    if m:
        name = m.group(1)
        n_cite = s.count(r'\citep{')
        n_ref = s.count(r'\ref{')
        words = len(s.split())
        with open(r'C:\EpiPrev\code\section_stats.txt', 'a', encoding='utf-8') as f:
            f.write(f'{name}: citep={n_cite}, ref={n_ref}, words={words}\n')

total_cite = body.count(r'\citep{')
total_ref = body.count(r'\ref{')
with open(r'C:\EpiPrev\code\section_stats.txt', 'a', encoding='utf-8') as f:
    f.write(f'TOTAL: citep={total_cite}, ref={total_ref}\n')

# Check unconverted citations
unc = re.findall(r'\([^)]+\d{4}[^)]*\)', body)
seen = set()
for u in unc:
    if '\\citep' not in u and 'Figure' not in u and 'Table' not in u and u not in seen:
        seen.add(u)
        with open(r'C:\EpiPrev\code\section_stats.txt', 'a', encoding='utf-8') as f:
            f.write(f'UNCITED: {u!r}\n')

# Check figure refs
fig_refs = re.findall(r'Figure\s+\d+|Fig\.\s+\d+', body)
with open(r'C:\EpiPrev\code\section_stats.txt', 'a', encoding='utf-8') as f:
    f.write(f'Figure refs: {sorted(set(fig_refs))[:20]}\n')

print('Done')
