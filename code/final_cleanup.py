import os, shutil, zipfile
from pathlib import Path
root=Path(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS')
# supplementary canonical
sup=Path(r'C:\EpiPrev\manuscript\final_paper\supplementary_frontiers.tex')
if not sup.exists(): sup=Path(r'C:\EpiPrev\manuscript\final_paper\supplement.tex')
shutil.copy2(sup, root/'supplementary.tex')
# remove stale/auxiliary/duplicate root files
remove=['main.aux','main.bbl','main.blg','main.log','main.out','EpiCENSUS_main.pdf','REPORT.md']
for n in remove:
 p=root/n
 if p.exists(): p.unlink()
# keep exactly main.tex, supplementary.tex, references.bib, figures, template assets, prompts/code, and one final pdf generated anew
# compile root
import subprocess
os.chdir(root)
for args in [['pdflatex','-interaction=nonstopmode','main.tex'],['bibtex','main'],['pdflatex','-interaction=nonstopmode','main.tex'],['pdflatex','-interaction=nonstopmode','main.tex']]:
 subprocess.run(args, capture_output=True, text=True)
shutil.copy2(root/'main.pdf', root/'EpiCENSUS_main.pdf')
# remove compile artifacts again
for n in ['main.aux','main.bbl','main.blg','main.log','main.out']:
 p=root/n
 if p.exists(): p.unlink()
# zip clean package
zip_path=Path(r'C:\Users\TS\Desktop\EpiCENSUS_Final_Package.zip')
if zip_path.exists(): zip_path.unlink()
with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
 for p in root.rglob('*'):
  if p.is_file() and p.name not in ['main.pdf'] and p.suffix not in ['.aux','.bbl','.blg','.log','.out']:
   z.write(p,p.relative_to(root.parent))
print('root files:',sorted(p.name for p in root.iterdir() if p.is_file()))
print('dirs:',sorted(p.name for p in root.iterdir() if p.is_dir()))
print('pdf MB:',round((root/'main.pdf').stat().st_size/1e6,2))
print('zip MB:',round(zip_path.stat().st_size/1e6,2))