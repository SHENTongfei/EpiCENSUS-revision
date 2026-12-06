# -*- coding: utf-8 -*-
body = open(r'C:/EpiPrev/manuscript/final_paper/body_fixed.tex','r',encoding='utf-8').read()
main = open(r'C:/Users/TS/Desktop/Frontiers_Immunology_Manuscript/EpiCENSUS/main.tex','r',encoding='utf-8').read()

out = []
out.append(f'body_fixed size: {len(body)}')
out.append(f'main.tex size: {len(main)}')
out.append(f'body has neural tangent: {"neural tangent" in body}')
out.append(f'body has lottery ticket: {"lottery ticket" in body}')
out.append(f'body has Wolynes: {"Wolynes" in body}')

# Check discussion section
ds_start = body.index('\\section{Discussion}')
ds_end = body.index('\\section{Materials')
ds = body[ds_start:ds_end]
out.append(f'discussion length: {len(ds)} chars')

import re
cites_ds = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', ds))
out.append(f'discussion cites: {cites_ds}')

# Check where extra text is
for kw in ['neural tangent', 'lottery ticket', 'Wolynes', 'Jacot', 'Avsec']:
    idx = body.find(kw)
    if idx >= 0:
        for sec_name, sec_start_marker, sec_end_marker in [
            ('Intro', '\\section{Introduction}', '\\section{Results}'),
            ('Results', '\\section{Results}', '\\section{Discussion}'),
            ('Discussion', '\\section{Discussion}', '\\section{Materials'),
            ('Methods', '\\section{Materials and methods}', '\\section{Conclusion}'),
            ('Conclusion', '\\section{Conclusion}', None),
        ]:
            si = body.rfind(sec_start_marker, 0, idx)
            if si >= 0:
                out.append(f'{kw}: found in {sec_name} at pos {idx}')
                break

# Check conclusion
cl_start = body.index('\\section{Conclusion}')
cl_end = body.index('\\section*{Conflict')
cl = body[cl_start:cl_end]
cites_cl = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', cl))
out.append(f'conclusion cites: {cites_cl}')

# Check main.tex
cites_main = len(re.findall(r'\\cite(?:p)?\{[^}]+\}', main))
has_input = r'\input{body_fixed}' in main
out.append(f'main.tex cites: {cites_main}')
out.append(f'main has input: {has_input}')

open(r'C:/EpiPrev/code/debug2.txt','w',encoding='utf-8').write('\n'.join(out))
print('DONE')
