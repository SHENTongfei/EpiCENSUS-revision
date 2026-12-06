# -*- coding: utf-8 -*-
"""Final steward reconciliation: verify manuscript matches real Frontiers conventions
(word count, table count, formula count, structure) and report any over-execution."""
import re

# ---- From the built Frontiers main.tex ----
main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()

# Extract body text (rough word count, excluding preamble/tables/figures/citations)
# Word count of prose
body = main[main.find(r'\begin{abstract}'):main.find(r'\bibliographystyle')]
# strip latex
prose = re.sub(r'\\citep\{[^}]*\}', 'CITE', body)
prose = re.sub(r'\\ref\{[^}]*\}', 'REF', prose)
prose = re.sub(r'\\cite[a-z]*\{[^}]*\}', 'CITE', prose)
prose = re.sub(r'\\label\{[^}]*\}', '', prose)
prose = re.sub(r'\\textbf\{([^}]*)\}', r'\1', prose)
prose = re.sub(r'\\textit\{([^}]*)\}', r'\1', prose)
prose = re.sub(r'\\emph\{([^}]*)\}', r'\1', prose)
prose = re.sub(r'\\section\*?\{([^}]*)\}', r'\n\1\n', prose)
prose = re.sub(r'\\subsection\{([^}]*)\}', r'\n\1\n', prose)
prose = re.sub(r'\\begin\{equation\*?\}|\\end\{equation\*?\}|\\begin\{align\*?\}|\\end\{align\*?\}', ' ', prose)
prose = re.sub(r'\\[a-zA-Z]+', '', prose)  # remove remaining latex commands
prose = re.sub(r'[{}]', '', prose)
prose = re.sub(r'\$', '', prose)
words = len(prose.split())

# counts
tables = len(re.findall(r'\\begin\{table', main))
equations = len(re.findall(r'\\begin\{(equation|align)', main))
figures = len(re.findall(r'\\begin\{figure', main))
cited_groups = len(re.findall(r'\\citep\{', main))
# unique keys
used = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', main) for k in m.split(',') if k.strip())

print('=== STEWARD RECONCILIATION ===')
print(f'Body word count (excl refs/figures): ~{words}')
print(f'Tables: {tables}   (Frontiers papers: ~4-6)')
print(f'Equations: {equations}   (Frontiers papers: ~4-8)')
print(f'Figures: {figures}   (incl 2 placeholders)')
print(f'citep groups: {cited_groups}, unique citation keys: {len(used)}')
print(f'  > Abstract: {"0" if "abstract" else "?"} citations expected (zero-citation rule)')
# verify abstract has no citations
ab = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', main, re.DOTALL).group(1)
print(f'  > Abstract citations: {len(re.findall(r"\\\\cite", ab))} (must be 0)')
# section breakdown
for name, marker in [('Introduction','\\section{Introduction}'),('Results','\\section{Results}'),
                     ('Discussion','\\section{Discussion}'),('Methods','\\section{Materials and methods}'),
                     ('Conclusion','\\section{Conclusion}')]:
    i = main.find(marker); j = main.find('\\section{', i+1) if i>=0 else -1
    if i>=0 and j<0: j = main.find('\\section', i+2)
    if i>=0:
        seg = main[i:j] if j>i else main[i:]
        keys = set(k.strip() for m in re.findall(r'citep\{([^}]+)\}', seg) for k in m.split(',') if k.strip())
        print(f'  {name}: {len(keys)} unique citation keys')