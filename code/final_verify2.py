# -*- coding: utf-8 -*-
import re, os, shutil, subprocess, glob
root=r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers'
log=open(root+'\\main.log',encoding='utf-8',errors='replace').read()
pages=re.findall(r'Output written on \S+ \((\d+) page',log)
undef=[l for l in log.split('\n') if 'undefined' in l.lower() and ('citation' in l.lower() or 'reference' in l.lower())]
errs=[l for l in log.split('\n') if re.search(r'(! |Emergency)',l)]
bib=open(root+'\\main.blg',encoding='utf-8',errors='replace').read()
warn=[l for l in bib.split('\n') if 'Warning' in l or 'error' in l.lower()]
main=open(root+'\\main.tex',encoding='utf-8').read(); refs=open(root+'\\references.bib',encoding='utf-8').read()
keys=set(k.strip() for m in re.findall(r'citep\{([^}]+)\}',main) for k in m.split(',') if k.strip())
bk=set(re.findall(r'@\w+\{([^,]+),',refs))
fl=set(re.findall(r'\\label\{(fig:[^}]+)\}',main)); fr=set(re.findall(r'\\ref\{(fig:[^}]+)\}',main))
tl=set(re.findall(r'\\label\{(tab:[^}]+)\}',main)); tr=set(re.findall(r'\\ref\{(tab:[^}]+)\}',main))
print('pages',pages,'undef',len(undef),'errors',len(errs),'bibwarn',len(warn),'unique',len(keys),'invalid',len(keys-bk))
print('dangling figures',sorted(fr-fl),'dangling tables',sorted(tr-tl),'abstract cites',len(re.findall(r'\\cite',re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}',main,re.S).group(1))))
pdf=root+'\\main.pdf'; out=r'C:\EpiPrev\code\finalpages'
os.makedirs(out,exist_ok=True)
for f in glob.glob(out+'\\*.png'): os.remove(f)
subprocess.run(['pdftoppm','-png','-r','80',pdf,out+'\\pg'],check=True)
print('rendered pages',len(glob.glob(out+'\\*.png')))
shutil.copy(pdf,r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\EpiCENSUS_main.pdf')
print('pdf mb',round(os.path.getsize(pdf)/1e6,2))