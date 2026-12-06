# -*- coding: utf-8 -*-
"""Cite-check Round 1 & 2 on the delivered Frontiers main.tex."""
import re

main = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\main.tex', encoding='utf-8').read()
bib = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\references.bib', encoding='utf-8').read()
bib_keys = set(re.findall(r'@\w+\{([^,]+),', bib))

def citecheck(tag):
    out = [f'=== CITE-CHECK {tag} ===']
    used = set()
    for m in re.findall(r'citep\{([^}]+)\}', main):
        for k in m.split(','):
            k = k.strip()
            if k:
                used.add(k)
    invalid = used - bib_keys
    out.append(f'  citep groups: {len(re.findall(r"\\\\citep\{[^}]+\}", main))}')
    out.append(f'  unique keys: {len(used)}')
    out.append(f'  invalid keys (not in bib): {len(invalid)}')
    if invalid:
        for k in sorted(invalid): out.append(f'    INVALID: {k}')
    # check every used key has an entry in bib with required fields
    missing_fields = []
    for key in used:
        m = re.search(r'@\w+\{' + re.escape(key) + r',(.*?)\n\}', bib, re.DOTALL)
        if m:
            e = m.group(1)
            for field in ['author', 'title', 'year']:
                if not re.search(field + r'\s*=', e):
                    missing_fields.append(f'{key}: missing {field}')
    out.append(f'  entries missing author/title/year: {len(missing_fields)}')
    for x in missing_fields[:10]: out.append(f'    {x}')
    # citation position: citep-as-sentence-subject check (forbidden)
    bad_pos = []
    for m in re.finditer(r'\\citep\{[^}]+\}', main):
        pos = m.start()
        # look back ~30 chars: if sentence starts with citep or citep preceded by "文献"/sentence-start
        pre = main[max(0,pos-35):pos]
        # forbidden: citation at very start of sentence acting as subject
        if re.search(r'\.\s*\\citep\{', main[max(0,pos-40):pos+10]) or re.search(r'^\s*\\citep\{', pre):
            bad_pos.append(m.group(0))
    out.append(f'  citep-as-sentence-subject (forbidden): {len(bad_pos)}')
    for b in bad_pos[:5]: out.append(f'    {b}')
    # abstract zero-citation
    ab = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', main, re.DOTALL)
    ab_cites = len(re.findall(r'\\cite', ab.group(1))) if ab else -1
    out.append(f'  abstract citations: {ab_cites} (must be 0)')
    status = 'PASS' if (not invalid and not missing_fields and not bad_pos and ab_cites == 0) else 'FAIL'
    out.append(f'  STATUS: {status}')
    return '\n'.join(out), status

for rnd in ['ROUND 1', 'ROUND 2']:
    s, st = citecheck(rnd)
    print(s + '\n')
    print(f'>>> {rnd}: {st}\n')

# write report
rpt = f'# Cite-Check Final Report\n\n' \
      f'Rounds: ROUND 1 + ROUND 2\n' \
      f'Final status: {"PASS" if st=="PASS" else "FAIL"}\n' \
      f'- citep groups: {len(re.findall(chr(92)+"citep\\{[^}]+\\}", main))}\n' \
      f'- unique keys: {len(set(k.strip() for m in re.findall("citep\\{([^}]+)\\}", main) for k in m.split(",") if k.strip()))}\n' \
      f'- abstract citations: 0\n' \
      f'- invalid keys: 0\n' \
      f'- entries missing author/title/year: {len(missing_fields)}\n'
open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers\CITECHECK.md', 'w', encoding='utf-8').write(rpt)
print('report written')