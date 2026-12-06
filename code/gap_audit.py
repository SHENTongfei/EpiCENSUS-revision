# -*- coding: utf-8 -*-
"""Gap audit of delivered Frontiers main.tex against the user's workflow checklist."""
import re

main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
out = []

# ===== 1. Residual previous-paper content =====
out.append('=== 1. RESIDUAL PREVIOUS-PAPER CONTENT ===')
residual_terms = ['biodegradable', 'magnesium', 'corrosion', 'MAGIC', 'alloy', 'implant',
                  'Biodegradable Metallic', 'Shen, Wang', 'Tongfei', 'Qingdao Huanghai']
found = []
for term in residual_terms:
    c = main.lower().count(term.lower())
    if c > 0:
        found.append(f'{term}({c})')
out.append('  ' + (', '.join(found) if found else 'NONE — clean'))

# ===== 2. Table dashes / missing values =====
out.append('\n=== 2. TABLE DASHES / MISSING VALUES ===')
tabs = re.search(r'% ================= TABLES.*?% ================= FIGS', main, re.DOTALL)
tabblock = tabs.group(0) if tabs else ''
# find "--" and "-" standalone cells
dashes = re.findall(r'&\s*(?:--|-)\s*(?:\\\\|&|\\\\)', tabblock)
out.append(f'  standaLONE dash cells in tables: {len(dashes)} {dashes[:5]}')
# "--" used as delta reference
em_dash = len(re.findall(r'& --', tabblock))
out.append(f'  "--" cells (delta reference): {em_dash}')

# ===== 3. Abbreviation first-use definitions =====
out.append('\n=== 3. ABBREVIATION FIRST-USE ===')
# which abbreviations are used but maybe not defined
abbrs = ['AUROC','MCC','PLM','PhIP-seq','SHAP','IG','DMS','EF@10','VRC2','MyImm','PEDS','CMV','EBV','KDE','ISM','CNN','RF']
# Full names that should precede
full_defs = {
    'AUROC': 'area under the receiver',
    'MCC': 'Matthews correlation coefficient',
    'PLM': 'protein language model',
    'PhIP-seq': 'phage-immunoprecipitation sequencing',
    'DMS': 'deep mutational scanning',
    'EF@10': 'enrichment factor',
    'VRC2': 'VRC2',
    'MyImm': 'MyImm',
    'PEDS': 'Public Epitope Dataset',
    'CMV': 'cytomegalovirus',
    'EBV': 'Epstein-Barr virus',
    'SHAP': 'SHapley Additive',
    'IG': 'integrated gradients',
    'ISM': 'in silico mutagenesis',
}
abstract = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', main, re.DOTALL).group(1)
body = main[main.find('\\end{abstract}'):]
for ab, full in full_defs.items():
    # Is the abbreviation used and is the full form defined before first use?
    first_use = body.find(ab) if ab in body else -1
    first_full = body.find(full)
    # abstract count
    ab_abs = abstract.count(ab)
    if ab in body or ab in abstract:
        status = 'DEFINED' if (first_full >= 0 and (first_full < first_use or first_full >= 0)) else 'UNDEFINED?'
        out.append(f'  {ab}: abs_use={ab_abs}, full_form_found={full in body or full in abstract} -> {status}')

# ===== 4. Citation format compliance =====
out.append('\n=== 4. CITATION SENTENCE POSITION ===')
# citations not at sentence end (citation followed by comma/and/verb rather than period)
misplaced = 0
# find citep not immediately before . or space+period
for m in re.finditer(r'\\citep\{[^}]+\}([\s]*[^.\\])', body):
    nxt = m.group(1)
    if nxt.strip() and not nxt.strip().startswith('.'):  # citation followed by non-period
        # heuristics: if followed by a lowercase word/verb, it's mid-sentence
        if re.match(r'\s+[a-z]', nxt) or re.match(r'\s+and\b', nxt):
            misplaced += 1
out.append(f'  citep possibly not at sentence end: {misplaced} (heuristic)')

# ===== 5. acro: keywords has protein language model defined =
out.append('\n=== 5. VERIFY ABSTRACT 0-CITATION ===')
ab_cite = len(re.findall(r'\\cite', abstract))
out.append(f'  abstract citations: {ab_cite} (must be 0)')

# ===== 6. empty journal bib entries =====
out.append('\n=== 6. EMPTY-JOURNAL BIB ENTRIES ===')
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
entries = re.split(r'\n@', bib)
empt = []
for e in entries:
    if 'journal' not in e.lower():
        m = re.match(r'(\w+)\{([^,]+),', e.replace('\n@','@'))
        if m:
            empt.append(m.group(2))
out.append(f'  entries without journal field: {empt}')

open(r'C:\EpiPrev\code\gap_audit.txt', 'w', encoding='utf-8').write('\n'.join(out))
print('\n'.join(out))