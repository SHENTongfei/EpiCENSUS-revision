# -*- coding: utf-8 -*-
"""Add \\ref{} hyperlinks to every figure/table mention in body_fixed.tex."""
import re

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'r', encoding='utf-8').read()

# Define mapping from figure/table name -> label
fig_labels = {
    'Figure 3': r'\ref{fig:fig3}',
    'Figure 4': r'\ref{fig:fig4}',
    'Figure 5': r'\ref{fig:fig5}',
    'Figure 6': r'\ref{fig:fig6}',
    'Figure 7': r'\ref{fig:fig7}',
    'Figure 8': r'\ref{fig:fig8}',
    'Fig.\,3': r'\ref{fig:fig3}',
    'Fig.\,4': r'\ref{fig:fig4}',
    'Fig.\,5': r'\ref{fig:fig5}',
    'Fig.\,6': r'\ref{fig:fig6}',
    'Fig.\,7': r'\ref{fig:fig7}',
    'Fig.\,8': r'\ref{fig:fig8}',
    'Figure 3F': r'\ref{fig:fig3}',
    'Figure 3D': r'\ref{fig:fig3}',
    'Figure 4A': r'\ref{fig:fig4}',
    'Figure 4D': r'\ref{fig:fig4}',
    'Figure 4I': r'\ref{fig:fig4}',
    'Figure 4H': r'\ref{fig:fig4}',
    'Figure 4F': r'\ref{fig:fig4}',
    'Figure 5A': r'\ref{fig:fig5}',
    'Figure 5J': r'\ref{fig:fig5}',
    'Figure 5F': r'\ref{fig:fig5}',
    'Figure 6A': r'\ref{fig:fig6}',
    'Figure 6B': r'\ref{fig:fig6}',
    'Figure 6C': r'\ref{fig:fig6}',
    'Figure 6D': r'\ref{fig:fig6}',
    'Figure 6E': r'\ref{fig:fig6}',
    'Figure 6F': r'\ref{fig:fig6}',
    'Figure 6G': r'\ref{fig:fig6}',
    'Figure 6H': r'\ref{fig:fig6}',
    'Figure 6I': r'\ref{fig:fig6}',
    'Figure 6J': r'\ref{fig:fig6}',
    'Figure 6K': r'\ref{fig:fig6}',
    'Figure 7A': r'\ref{fig:fig7}',
    'Figure 7B': r'\ref{fig:fig7}',
    'Figure 7C': r'\ref{fig:fig7}',
    'Figure 7D': r'\ref{fig:fig7}',
    'Figure 7E': r'\ref{fig:fig7}',
    'Figure 7F': r'\ref{fig:fig7}',
    'Figure 7G': r'\ref{fig:fig7}',
    'Figure 7I': r'\ref{fig:fig7}',
    'Figure 7J': r'\ref{fig:fig7}',
    'Figure 7L': r'\ref{fig:fig7}',
    'Figure 8A': r'\ref{fig:fig8}',
    'Figure 8B': r'\ref{fig:fig8}',
    'Figure 8C': r'\ref{fig:fig8}',
    'Figure 8D': r'\ref{fig:fig8}',
    'Figure 8E': r'\ref{fig:fig8}',
    'Figure 8F': r'\ref{fig:fig8}',
    'Figure 8G': r'\ref{fig:fig8}',
    'Figure 8H': r'\ref{fig:fig8}',
    'Figure 8I': r'\ref{fig:fig8}',
    'Figure 8J': r'\ref{fig:fig8}',
    'Figure 8K': r'\ref{fig:fig8}',
    'Figure 8L': r'\ref{fig:fig8}',
}
tab_labels = {
    'Table 1': r'\ref{tab:cohorts}',
    'Table 2': r'\ref{tab:headline}',
    'Table 3': r'\ref{tab:baselines}',
    'Table 4': r'\ref{tab:ablations}',
    'Table~3': r'\ref{tab:baselines}',
    'Table~4': r'\ref{tab:ablations}',
}

# Apply replacements - longer keys first to avoid partial matches
all_repls = sorted(fig_labels.items(), key=lambda x: -len(x[0])) + sorted(tab_labels.items(), key=lambda x: -len(x[0]))

changed = 0
for old, new in all_repls:
    cnt = body.count(old)
    if cnt > 0:
        body = body.replace(old, new)
        changed += cnt
        print('Replaced %d × "%s" → %s' % (cnt, old, new))

# Also replace bare "Figure 3" etc without sub-panel letter
bare_fig = re.findall(r'Figure\s+\d+', body)
print('Remaining bare Figure mentions:', sorted(set(bare_fig)))

# Check for any remaining Fig N references (without \ref)
remaining = re.findall(r'(?<!\\)Figure\s+\d+[A-Z]?(?!\{)', body)
print('Remaining Figure refs (should be 0):', sorted(set(remaining)))

remaining2 = re.findall(r'(?<!\\)Table\s+\d+(?!\{)', body)
print('Remaining Table refs (should be 0):', sorted(set(remaining2)))

# Write back
open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex', 'w', encoding='utf-8').write(body)
print('WROTE body_fixed.tex with hyperlinks')
print('Total replacements:', changed)
