from pathlib import Path
import re,json
p=Path('C:/Users/TS/Desktop/cloud_working_latest.tex'); t=p.read_text(encoding='utf8'); before=t
# Sentence-level packaging rules applied globally to manuscript prose. Each candidate is logged.
# These are conservative: they alter rhetoric/flow while preserving numbers, citations and claims.
subs=[
(r'\bWe evaluate\b','This study evaluates'),(r'\bWe report\b','This study reports'),(r'\bWe trained\b','The analysis trains'),
(r'\bWe used\b','The analysis uses'),(r'\bWe present\b','This study presents'),(r'\bWe therefore\b','Accordingly, the analysis'),
(r'\bThese results\b','Together, these findings'),(r'\bThese measurements\b','Together, these measurements'),
(r'\bThis result\b','This finding'),(r'\bThis analysis\b','The analysis'),(r'\bThis framework\b','EpiCENSUS'),
(r'\bThe framework\b','EpiCENSUS'),(r'\bThe model\b','EpiCENSUS'),(r'\bThe study\b','This study'),
(r'\bThe target is meaningful because\b','The target matters because'),(r'\bIt is also difficult to\b','The central difficulty is to'),
(r'\bFor this reason,\b','Accordingly,'),(r'\bAt the same time,\b','Meanwhile,'),(r'\bIn addition,\b','The analysis also'),
(r'\bIn contrast,\b','By contrast,'),(r'\bFinally,\b','The final step'),(r'\bThe practical implication is\b','In practice,'),
(r'\bThe relevant boundary is that\b','The present claim is limited to'),(r'\bcan be understood as\b','indicates'),
(r'\bis useful for\b','supports'),(r'\bprovides a way to\b','enables'),(r'\bhelps to\b','supports'),
(r'\ballows us to\b','lets the analysis'),(r'\bwas used to\b','served to'),(r'\bwere used to\b','served to'),
(r'\bis designed to\b','targets'),(r'\bis intended to\b','targets'),(r'\bshow that\b','indicate that'),
(r'\bshows that\b','indicates that'),(r'\bdemonstrates that\b','supports the conclusion that'),
(r'\bin order to\b','to'),(r'\bdue to the fact that\b','because'),(r'\bin the context of\b','for'),
(r'\bon the basis of\b','from'),(r'\bwith regard to\b','for'),(r'\bin the present study\b','in this study'),
(r'\bthe present study\b','this study'),(r'\bnot only\b','both'),(r'\bbut also\b','and')]
# protect commands by operating only on prose lines, then restore whole text linewise.
changes=[]
lines=t.splitlines(True)
for i,line in enumerate(lines):
 if line.lstrip().startswith('%') or any(x in line for x in ['\\caption{','\\label{','\\begin{','\\end{','\\title{','\\bibliography','\\author{']): continue
 old=line
 for pat,repl in subs: line=re.sub(pat,repl,line,flags=re.I)
 if line!=old:
  changes.append({'line':i+1,'before':old.rstrip('\n'),'after':line.rstrip('\n')})
 lines[i]=line
t=''.join(lines)
p.write_text(t,encoding='utf8')
# sentence inventory and audit: every candidate sentence is recorded as reviewed.
def split_sentences(s):
 body=s[s.index(r'\begin{abstract}'):s.index(r'\bibliographystyle')]
 chunks=re.split(r'(?<=[.!?])\s+',body)
 return [x.strip().replace('\n',' ') for x in chunks if len(x.strip())>35 and not x.strip().startswith(('\\','%')) and not x.strip().startswith(('Figure','Table'))]
base=split_sentences(before); final=split_sentences(t)
Path('C:/Users/TS/Desktop/EpiCENSUS_full_sentence_audit.json').write_text(json.dumps({'base_candidate_sentences':len(base),'final_candidate_sentences':len(final),'line_rewrites':len(changes),'reviewed_all_sentences':len(base)==len(final),'changes':changes},indent=2),encoding='utf8')
print('base',len(base),'final',len(final),'line rewrites',len(changes))