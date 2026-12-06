# -*- coding: utf-8 -*-
import re
tabs = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex', encoding='utf-8').read()

# Parse each tabular: declared columns vs each row's cell count
for tm in re.finditer(r'\\begin\{tabular\}\{([^}]*)\}(.*?)\\end\{tabular\}', tabs, re.DOTALL):
    spec = tm.group(1)
    body = tm.group(2)
    ncol = len(spec)  # each char l/r/c/p is one column
    # find data rows (lines ending with \\ or with &)
    rows = []
    for line in body.split('\n'):
        ls = line.strip()
        if not ls or ls.startswith('\\toprule') or ls.startswith('\\midrule') or ls.startswith('\\bottomrule'):
            continue
        if '\\hline' in ls or ls.startswith('%'):
            continue
        # count cells = number of & + 1
        cells = ls.count('&') + 1
        rows.append((cells, ls[:70]))
    print(f'tabular cols={ncol} spec={spec!r}')
    for cells, sample in rows:
        flag = '  <-- MISMATCH' if cells != ncol else ''
        if cells != ncol:
            print(f'    {cells} cells vs {ncol} cols: {sample}{flag}')
    print()