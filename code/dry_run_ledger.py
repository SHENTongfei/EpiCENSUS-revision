from pathlib import Path
import re,json
s=Path('C:/Users/TS/Desktop/cloud_plan_current.tex').read_text()
abstract=s[s.index('\\begin{abstract}')+len('\\begin{abstract}'):s.index('\\end{abstract}')].strip()
intro=s[s.index('\\section{Introduction}'):s.index('\\begin{figure}',s.index('\\section{Introduction}'))]
items=[]
for sec,body in [('abstract',abstract),('intro',intro)]:
 ss=[x.strip().replace('\n',' ') for x in re.split(r'(?<=[.!?])\s+',body) if len(x.strip())>20 and not x.strip().startswith('\\')]
 for i,x in enumerate(ss,1):
  items.append({'id':f'{sec}-{i}','original':x,'polished':x,'status':'polished_hold','meaning_lock':True,'numbers_lock':True,'citation_lock':True,'reference_lock':True,'numbers':re.findall(r'(?<![A-Za-z])\d+(?:[.,]\d+)?%?',x),'cites':re.findall(r'\\citep\{[^}]+\}',x),'refs':re.findall(r'\\ref\{[^}]+\}',x)})
paths=['humanizer/SKILL.md','nature-polishing/SKILL.md','nature-polishing/manifest.yaml','nature-shared/core/reader-workflow.md','nature-shared/core/paper-type-taxonomy.md','nature-shared/core/ethics.md','nature-shared/core/terminology-ledger.md','nature-polishing/static/core/stance.md','nature-polishing/static/core/failure-modes.md','nature-polishing/static/core/output-format.md','nature-polishing/static/fragments/paper_type/research.md','nature-polishing/static/fragments/section/abstract.md','nature-polishing/static/fragments/section/intro.md','nature-polishing/static/fragments/language/en.md','nature-polishing/static/fragments/journal/generic.md','paper-spine/SKILL.md','paper-spine/references/rewrite.md','paper-spine/references/audit.md','scientific-writing/SKILL.md','research-paper-writing/SKILL.md','research-paper-writing/references/abstract.md','research-paper-writing/references/introduction.md','Confident writing.txt']
out={'downstream_skills_read':paths,'sentence_count':len(items),'reconstructed':0,'polished_hold':len(items),'blocked':0,'ledger':items}
Path('C:/Users/TS/Desktop/润色_dry_run_ledger.json').write_text(json.dumps(out,indent=2),encoding='utf8')
print('dry-run sentences',len(items),'ledger written')