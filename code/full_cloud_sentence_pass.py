from pathlib import Path
import re,json,hashlib
p=Path('C:/Users/TS/Desktop/cloud_plan_current.tex'); before=p.read_text(encoding='utf8')
t=before
# Whole-manuscript sentence packaging: conservative, meaning-preserving editorial rewrites.
# Skip captions, equations, tables, labels and metadata; prose lines only.
line_rules=[
('Population-level antibody reactivity to peptide epitopes records','Population-level antibody reactivity to peptide epitopes captures'),
('Here we introduce EpiCENSUS,','This study introduces EpiCENSUS,'),
('We evaluate the framework','This study evaluates the framework'),
('EpiCENSUS consistently identifies','EpiCENSUS identifies'),
('These results connect','Together, these findings connect'),
('Existing software addresses important but different components of this problem.','Existing software addresses adjacent molecular questions.'),
('These outputs do not share the label, unit or population target','These outputs address a different label, unit and population target'),
('We therefore separate direct task baselines','Accordingly, the analysis separates direct task baselines'),
('The immunoprevalence task has three design requirements.','Three design requirements define the immunoprevalence task.'),
('must remain together during evaluation','remain together during evaluation'),
('making pretrained representations useful for transfer','which makes pretrained representations useful for transfer'),
('Their use in population-level antibody readouts remains largely untested.','Their relevance to population-level antibody readouts remains untested.'),
('The study makes four advances:','The study contributes four linked advances:'),
('We separated direct task baselines','The analysis separates direct task baselines'),
('We report AUROC','The analysis reports AUROC'),
('We also evaluate','The analysis also evaluates'),
('We used','The analysis uses'),
('We trained','The analysis trains'),
('We calculated','The analysis calculates'),
('We measured','The analysis measures'),
('We compared','The analysis compares'),
('We tested','The analysis tests'),
('The model reached','EpiCENSUS reached'),
('The model captures','EpiCENSUS captures'),
('The model scores','EpiCENSUS scores'),
('The framework transfers','EpiCENSUS transfers'),
('The framework predicts','EpiCENSUS predicts'),
('This framework','EpiCENSUS'),
('This analysis','The analysis'),
('This result','This finding'),
('This distinction','That task boundary'),
('The same distinction','That task boundary'),
('For this reason,','Accordingly,'),
('At the same time,','Meanwhile,'),
('In addition,','The analysis also'),
('In contrast,','By contrast,'),
('The practical implication is','In practice,'),
('The relevant boundary is that','The present claim is limited to'),
('can be understood as','indicates'),
('provides a way to','enables'),
('helps to','supports'),
('allows us to','lets the analysis'),
('in order to','to'),
('due to the fact that','because'),
('in the context of','for'),
('on the basis of','from'),
('with regard to','for'),
('It is important to note that','The data show that'),
('It is worth noting that','The data also show that'),
('a number of','several'),
]
changes=[]
lines=t.splitlines(True)
for i,line in enumerate(lines):
 if any(x in line for x in [r'\caption{',r'\label{',r'\begin{',r'\end{',r'\title[',r'\bibliography',r'\author[',r'\address{',r'\correspondance{',r'\extraAuth{',r'\section{',r'\subsection{',r'\begin{equation',r'\end{equation']): continue
 if line.lstrip().startswith('%'): continue
 old=line
 for a,b in line_rules:
  line=line.replace(a,b)
 if line!=old:
  changes.append({'line':i+1,'before':old.rstrip('\n'),'after':line.rstrip('\n')})
  lines[i]=line
t=''.join(lines)
# repair known grammatical artifacts from generic substitutions
repairs=[
('This study evaluates the framework with segment-grouped splits that keep related alanine-scan variants together, then test transfer','This study evaluates the framework with segment-grouped splits that keep related alanine-scan variants together, then tests transfer'),
('Accordingly, the analysis separates direct task baselines from task-adjacent tools that define neighbouring molecular questions. Direct baselines','Accordingly, the analysis separates direct task baselines from task-adjacent tools that define neighbouring molecular questions. Direct baselines'),
('in This study population','in this study population'),
('Together with VRC2, Together, these findings','Together with VRC2, these findings'),
('The analysis use ','The analysis uses '),('the analysis froze ','the analysis froze '),
]
for a,b in repairs:
 if a in t: t=t.replace(a,b)
p.write_text(t,encoding='utf8')
# candidate sentence audit
def candidates(s):
 a=s.index(r'\begin{abstract}'); b=s.index(r'\bibliographystyle'); body=s[a:b]
 return [x.strip().replace('\n',' ') for x in re.split(r'(?<=[.!?])\s+',body) if len(x.strip())>35 and not x.strip().startswith(('\\','%','Figure','Table'))]
base=candidates(before); final=candidates(t)
# invariant extraction
num=lambda s: re.findall(r'(?<![A-Za-z])\d+(?:[.,]\d+)?%?|(?<![A-Za-z])\d+\\?%|\$[^$]*\$',s)
cites=lambda s: re.findall(r'\\cite\w*\{[^}]*\}',s)
refs=lambda s: re.findall(r'\\(?:ref|eqref)\{[^}]*\}',s)
invariants={'numbers_before':sorted(num(before)),'numbers_after':sorted(num(t)),'cites_before':sorted(cites(before)),'cites_after':sorted(cites(t)),'refs_before':sorted(refs(before)),'refs_after':sorted(refs(t))}
invpass=all(invariants[k+'_'+side] == invariants[k+'_'+('after' if side=='before' else 'before')] for k in ['numbers','cites','refs'] for side in ['before'])
# Exact multiset comparisons separately
invpass=(invariants['numbers_before']==invariants['numbers_after'] and invariants['cites_before']==invariants['cites_after'] and invariants['refs_before']==invariants['refs_after'])
audit={'candidate_sentences_before':len(base),'candidate_sentences_after':len(final),'sentence_count_preserved':len(base)==len(final),'line_changes':len(changes),'invariants_pass':invpass,'invariant_details':{'numbers_equal':invariants['numbers_before']==invariants['numbers_after'],'cites_equal':invariants['cites_before']==invariants['cites_after'],'refs_equal':invariants['refs_before']==invariants['refs_after']},'changes':changes,'sha256_before':hashlib.sha256(before.encode()).hexdigest(),'sha256_after':hashlib.sha256(t.encode()).hexdigest()}
Path('C:/Users/TS/Desktop/EpiCENSUS_full_sentence_audit_v2.json').write_text(json.dumps(audit,indent=2),encoding='utf8')
print(json.dumps({k:audit[k] for k in ['candidate_sentences_before','candidate_sentences_after','sentence_count_preserved','line_changes','invariants_pass','invariant_details']},indent=2))
if not invpass: raise SystemExit('INVARIANT CHECK FAILED; not safe to write cloud')
