# -*- coding: utf-8 -*-
"""Reorder Frontiers main.tex sections to published FII order:
Introduction -> Materials and methods -> Results -> Discussion -> Conclusion
and fix figure/table ref format to (Figure X)/(Table N)."""
import re

p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

# ---- 1. Reorder body sections ----
# Find section boundaries
def find_sec(name):
    return t.find('\\section{' + name + '}')

i_intro = find_sec('Introduction')
i_results = find_sec('Results')
i_disc = find_sec('Discussion')
i_methods = find_sec('Materials and methods')
i_concl = find_sec('Conclusion')
i_conflict = t.find(r'\section*{Conflict of Interest Statement}')

print(f'boundaries: Intro={i_intro}, Methods={i_methods}, Results={i_results}, Disc={i_disc}, Concl={i_concl}, Conflict={i_conflict}')

# Extract blocks
intro_block = t[i_intro:i_methods]           # Introduction .. before Materials
methods_block = t[i_methods:i_results]        # Materials .. before Results
results_block = t[i_results:i_disc]           # Results .. before Discussion
disc_block = t[i_disc:i_concl]                # Discussion .. before Conclusion
concl_block = t[i_concl:i_conflict]           # Conclusion .. before Conflict of Interest

# Verify blocks look right
for name, b in [('Intro', intro_block), ('Methods', methods_block), ('Results', results_block), ('Disc', disc_block), ('Concl', concl_block)]:
    first_line = b.strip().split('\n')[0][:60]
    print(f'  {name}: starts with "{first_line}"  first_sect={b.strip()[:30]}')

# Reassemble in correct order (verify Methods actually contains Materials and methods)
new_body = intro_block + methods_block + results_block + disc_block + concl_block

# Replace the old body region [i_intro : i_conflict]
t = t[:i_intro] + new_body + t[i_conflict:]
print('\nreordered: Intro -> Methods -> Results -> Disc -> Concl')

# ---- 2. Fix figure/table ref format ----
# Add "Figure " before \ref{fig:...} and "Table " before \ref{tab:...}
# Only in body text (not in \label). \ref only appears in text, safe to add prefix.
before_fig = len(re.findall(r'\\ref\{fig:', t))
before_tab = len(re.findall(r'\\ref\{tab:', t))
# Careful not to double-prefix: only add if not already preceded by "Figure "/"Table "
t = re.sub(r'(?<![Ff]igure\s)(?<![Tt]able\s)\\ref\{fig:', 'Figure \\\\ref{fig:', t)
t = re.sub(r'(?<![Tt]able\s)(?<![Ff]igure\s)\\ref\{tab:', 'Table \\\\ref{tab:', t)
after_fig = len(re.findall(r'Figure \\\\ref\{fig:', t))
after_tab = len(re.findall(r'Table \\\\ref\{tab:', t))
print(f'fig refs: {before_fig} -> prefixed {after_fig}')
print(f'tab refs: {before_tab} -> prefixed {after_tab}')

open(p, 'w', encoding='utf-8').write(t)
print('saved main.tex')