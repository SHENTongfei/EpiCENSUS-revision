# -*- coding: utf-8 -*-
"""Remove duplicate end-of-doc tables + switch floats to [!htbp]."""
import re
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex'
t = open(p, encoding='utf-8').read()

# ---- 1. Remove ALL table envs after the Acknowledgments section ----
ack = t.find(r'\section*{Acknowledgments}')
bib = t.find(r'\phantomsection')
print('Acknowledgments at', ack, '| phantomsection at', bib)
mid = t[ack:bib]
n_tabs_mid = mid.count(r'\begin{table}')
mid2 = re.sub(r'\\begin\{table\}.*?\\end\{table\}\n*', '', mid, flags=re.DOTALL)
# also drop the stale marker comment
mid2 = mid2.replace('% ================= TABLES (moved inline) =================', '')
t = t[:ack] + mid2 + t[bib:]
print('removed', n_tabs_mid, 'duplicate tables after Acknowledgments')

# ---- 2. Floats: [!htb] -> [!htbp] so large figs can use float pages inside Results ----
n1 = t.count('\\begin{figure}[!htb]')
t = t.replace('\\begin{figure}[!htb]', '\\begin{figure}[!htbp]')
n2 = t.count('\\begin{table}[!htb]')
t = t.replace('\\begin{table}[!htb]', '\\begin{table}[!htbp]')
print(f'figures [!htb]->[!htbp]: {n1}; tables: {n2}')

open(p, 'w', encoding='utf-8').write(t)

# verify
print('begin{table} now:', t.count(r'\begin{table}'))
print('begin{figure} now:', t.count(r'\begin{figure}'))
print('tables after Acknowledgments:', t[t.find(r'\section*{Acknowledgments}'):].count(r'\begin{table}'))