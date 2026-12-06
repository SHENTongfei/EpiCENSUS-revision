# -*- coding: utf-8 -*-
"""1) Swap Fig1/Fig2 order: pipeline -> end of Introduction (becomes Figure 1).
   2) Remove false '-- / 8 exceptions' note from Table 4 (baselines) caption."""
import re, shutil

p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

# ---- extract the two figure envs ----
env1 = re.search(r'\\begin\{figure\}\[!htbp\]\s*\\centering.*?\\label\{fig:fig1\}.*?\\end\{figure\}', t, re.DOTALL)
env2 = re.search(r'\\begin\{figure\}\[!htbp\]\s*\\centering.*?\\label\{fig:fig2\}.*?\\end\{figure\}', t, re.DOTALL)
assert env1 and env2, 'fig envs not found'
fig1_env = env1.group(0)   # pipeline (currently in Results, numbered 2)
fig2_env = env2.group(0)   # architecture (currently in Methods, numbered 1)

# remove both from current positions
t = t.replace(fig1_env + '\n\n', '', 1) if fig1_env + '\n\n' in t else t.replace(fig1_env, '', 1)
t = t.replace(fig2_env + '\n\n', '', 1) if fig2_env + '\n\n' in t else t.replace(fig2_env, '', 1)

# insert pipeline at END of Introduction (just before Methods section)
i_methods = t.find('\\section{Materials and methods}')
t = t[:i_methods] + fig1_env + '\n\n' + t[i_methods:]
print('pipeline moved to end of Introduction')

# insert architecture at Encoder stack subsection in Methods
i_enc = t.find('\\subsection{Encoder stack and fused representation}')
j = i_enc + len('\\subsection{Encoder stack and fused representation}')
t = t[:j] + '\n\n' + fig2_env + t[j:]
print('architecture re-inserted in Methods encoder subsection')

# ---- remove false dash note from baselines caption ----
t = re.sub(r'\s*-- = internal composition baselines not applicable under Dolphyn-style feature pipeline \(8 exceptions permitted per journal policy\)\.', '.', t)
print('false dash note removed:', '8 exceptions' not in t)

open(p, 'w', encoding='utf-8').write(t)

# ---- also fix tables.tex sources so future rebuilds inherit ----
for tables_path in [r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex',
                    r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\tables.tex']:
    try:
        s = open(tables_path, encoding='utf-8').read()
        s2 = re.sub(r'\s*-- = internal composition baselines not applicable under Dolphyn-style feature pipeline \(8 exceptions permitted per journal policy\)\.', '.', s)
        if s2 != s:
            open(tables_path, 'w', encoding='utf-8').write(s2)
            print('fixed', tables_path)
    except FileNotFoundError:
        pass

# verify order of figure labels in document
order = [m.group(1) for m in re.finditer(r'\\label\{(fig:fig\d)\}', t)]
print('figure label order in doc:', order)