# -*- coding: utf-8 -*-
"""Extract figure environments from working main.tex to reuse in Frontiers build."""
import re
work = open(r'C:\EpiPrev\manuscript\final_paper\main.tex', encoding='utf-8').read()
# extract all figure environments
figs = re.findall(r'\\begin\{figure\*?\}.*?\\end\{figure\*?\}', work, re.DOTALL)
print('figure envs found:', len(figs))
with open(r'C:\EpiPrev\code\figenvs.txt', 'w', encoding='utf-8') as f:
    for i, fg in enumerate(figs, 1):
        f.write(f'% ===== FIGURE {i} =====\n')
        f.write(fg + '\n\n')
print('saved figenvs.txt, first env label:', re.findall(r'\\label\{([^}]*)\}', figs[0]) if figs else 'none')