# -*- coding: utf-8 -*-
"""Fix main.tex to input the humanized body, recompile PDF."""
import re, shutil, subprocess, os

mk = r'C:\EpiPrev\manuscript\final_paper\main.tex'
with open(mk, 'r', encoding='utf-8') as f:
    main = f.read()

# Switch input from body_linked to body_fixed_humanized
old = r'\input{body_linked}'
new = r'\input{body_fixed_humanized}'
if old in main:
    main = main.replace(old, new)
    with open(mk, 'w', encoding='utf-8') as f:
        f.write(main)
    print('main.tex now inputs body_fixed_humanized')
else:
    print('WARNING: body_linked not found in main.tex')

# Recompile twice for refs
import subprocess
os.chdir(r'C:\EpiPrev\manuscript\final_paper')
for i in range(2):
    r = subprocess.run(['pdflatex','-interaction=nonstopmode','main.tex'],
                       capture_output=True, text=True)
    print(f'pass {i+1}: exit={r.returncode}')
print(open(r'C:\EpiPrev\manuscript\final_paper\main.log',encoding='utf-8',errors='ignore').read()[-1500:])