# -*- coding: utf-8 -*-
import os, re
# check bibtex log
log = r'C:\EpiPrev\code\bibtex.log'
if os.path.exists(log):
    t = open(log, encoding='utf-8', errors='replace').read()
    print('=== bibtex.log ===')
    print(t[:2000])
else:
    print('NO bibtex.log')
# check if .bbl exists
bbl = r'C:\EpiPrev\manuscript\final_paper\main.bbl'
print('\n.bbl exists:', os.path.exists(bbl))
if os.path.exists(bbl):
    print('.bbl size:', os.path.getsize(bbl))
# check bib file path resolution
bib = r'C:\EpiPrev\manuscript\refs\references.bib'
print('references.bib exists:', os.path.exists(bib))
print('relative ../refs/references from final_paper:', os.path.exists(r'C:\EpiPrev\manuscript\final_paper\..\refs\references.bib'))
# count entries in bbl
if os.path.exists(bbl):
    entries = len(re.findall(r'\\bibitem', open(bbl, encoding='utf-8', errors='replace').read()))
    print('bbl bibitems:', entries)