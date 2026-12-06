# -*- coding: utf-8 -*-
"""Move figures/tables from end-of-doc blocks INTO the body at their reference points.
Anchors: each figure goes right after the subsection heading that discusses it."""
import re

p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

# ---- 1. Extract figure envs from FIGURES block ----
fig_block_m = re.search(r'% ================= FIGURES =================\n(.*?)% ================= TABLES =================', t, re.DOTALL)
fig_block = fig_block_m.group(1)
figs = re.findall(r'\\begin\{figure\*?\}.*?\\end\{figure\*?\}', fig_block, re.DOTALL)
print('figures extracted:', len(figs))

# map figure env -> label
fig_by_label = {}
for fg in figs:
    m = re.search(r'\\label\{(fig:fig\d)\}', fg)
    if m:
        fig_by_label[m.group(1)] = fg
print('fig labels:', sorted(fig_by_label.keys()))

# ---- 2. Extract table envs from TABLES block ----
tab_block_m = re.search(r'% ================= TABLES =================\n(.*?)\\phantomsection', t, re.DOTALL)
tab_block = tab_block_m.group(1)
tabs = re.findall(r'\\begin\{table\}.*?\\end\{table\}', tab_block, re.DOTALL)
tab_by_label = {}
for tb in tabs:
    m = re.search(r'\\label\{(tab:[^}]+)\}', tb)
    if m:
        tab_by_label[m.group(1)] = tb
print('table labels:', sorted(tab_by_label.keys()))

# ---- 3. Remove both blocks from main text ----
t = t.replace(fig_block_m.group(0), '')
t = t.replace(tab_block_m.group(0), '% ================= TABLES (moved inline) =================\n\n\\phantomsection')

# ---- 4. Insert figures at anchors (after subsection heading) ----
def insert_after(t, anchor, insert):
    i = t.find(anchor)
    if i < 0:
        print('ANCHOR MISSING:', anchor[:60]); return t
    j = i + len(anchor)
    return t[:j] + '\n\n' + insert + t[j:]

fig_placements = [
    ('fig:fig1', '\\section{Results}'),  # pipeline at top of Results
    ('fig:fig3', '\\subsection{A segment-grouped benchmark resolves the true difficulty of immunoprevalence prediction}'),
    ('fig:fig4', '\\subsection{Cross-platform transfer to an independent VirScan cohort}'),
    ('fig:fig5', '\\subsection{Independent replication in an infant cohort}'),
    ('fig:fig6', '\\subsection{Every component of the architecture earns its place}'),
    ('fig:fig7', '\\subsection{A universal attribution lens that calibration does not touch}'),
    ('fig:fig8', '\\subsection{The model internalizes experimentally defined antibody-epitope landscapes}'),
]
for label, anchor in fig_placements:
    fg = fig_by_label.get(label)
    if not fg:
        print('MISSING', label); continue
    # force [!htb]
    fg2 = fg.replace('\\begin{figure}[h]', '\\begin{figure}[!htb]').replace('\\begin{figure*}[h]', '\\begin{figure*}[!htb]')
    t = insert_after(t, anchor, fg2)
    print('inserted', label, 'after', anchor[:50])

# fig2 (architecture) into Methods encoder subsection
fig2 = fig_by_label.get('fig:fig2')
if fig2:
    fig2 = fig2.replace('\\begin{figure}[h]', '\\begin{figure}[!htb]')
    anchor = '\\subsection{Encoder stack and fused representation}'
    t = insert_after(t, anchor, fig2)
    print('inserted fig:fig2 into Methods')

# ---- 5. Insert tables at anchors ----
tab_placements = [
    ('tab:cohorts',  '\\subsection{Cohorts, labels, and splits}'),
    ('tab:headline', '\\subsection{A segment-grouped benchmark resolves the true difficulty of immunoprevalence prediction}'),
    ('tab:baselines','\\subsection{Cross-platform transfer to an independent VirScan cohort}'),
    ('tab:ablations','\\subsection{Every component of the architecture earns its place}'),
    ('tab:genus',    '\\subsection{Cross-platform transfer to an independent VirScan cohort}'),
]
# genus must come AFTER baselines; insert sequentially with offsets handled by order of ops
for label, anchor in tab_placements:
    tb = tab_by_label.get(label)
    if not tb:
        print('MISSING table', label); continue
    tb2 = tb.replace('\\begin{table}[h]', '\\begin{table}[!htb]')
    t = insert_after(t, anchor, tb2)
    print('inserted', label)

open(p, 'w', encoding='utf-8').write(t)
print('\nsaved. figures now inline.')
# verify no FIGURES block remains
print('FIGURES block remains:', '================= FIGURES' in t)