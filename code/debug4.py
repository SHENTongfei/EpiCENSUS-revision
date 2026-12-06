# -*- coding: utf-8 -*-
import re, os

body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex','r',encoding='utf-8').read()
main = open(r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS/main.tex','r',encoding='utf-8').read()

out = []

# Check Discussion section content
ds_start = body.index('\\section{Discussion}')
ds_end = body.index('\\section{Materials')
ds = body[ds_start:ds_end]
out.append(f'Discussion length: {len(ds)} chars')
out.append(f'Discussion has neural tangent: {"neural tangent" in ds}')
out.append(f'Discussion has lottery ticket: {"lottery ticket" in ds}')
out.append(f'Discussion has Avsec: {"Avsec" in ds}')
pat = r'\\cite(?:p)?\{[^}]+\}'
cites_ds = len(re.findall(pat, ds))
out.append(f'Discussion cite count: {cites_ds}')

# Find which section has extra text
for kw in ['neural tangent', 'lottery ticket', 'Avsec', 'Zhou', 'Kaiser']:
    idx = body.find(kw)
    if idx >= 0:
        for sec_name, sec_start, sec_end in [
            ('Intro', '\\section{Introduction}', '\\section{Results}'),
            ('Results', '\\section{Results}', '\\section{Discussion}'),
            ('Discussion', '\\section{Discussion}', '\\section{Materials'),
            ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
            ('Conclusion', '\\section{Conclusion}', None),
        ]:
            si = body.rfind(sec_start, 0, idx)
            if si >= 0:
                out.append(f'{kw}: in {sec_name} at pos {idx}')
                break

# Check main.tex
out.append(f'main.tex size: {len(main)}')
out.append(f'body_fixed size: {len(body)}')
out.append(f'main has neural tangent: {"neural tangent" in main}')
out.append(f'main has Wolynes: {"Wolynes" in main}')
cites_main = len(re.findall(pat, main))
out.append(f'main cites: {cites_main}')

# Check Conclusion
cl_start = body.index('\\section{Conclusion}')
cl_end = body.index('\\section*{Conflict')
cl = body[cl_start:cl_end]
cites_cl = len(re.findall(pat, cl))
out.append(f'Conclusion cites: {cites_cl}')

# Check Intro
intro_start = body.index('\\section{Introduction}')
intro_end = body.index('\\section{Results}')
intro = body[intro_start:intro_end]
cites_intro = len(re.findall(pat, intro))
out.append(f'Introduction cites: {cites_intro}')

open(r'C:/EpiPrev/code/debug4.txt','w',encoding='utf-8').write('\n'.join(out))
print('DONE')
