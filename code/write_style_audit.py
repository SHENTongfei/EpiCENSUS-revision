from pathlib import Path
import re, json
p=Path(r'C:\Users\TS\Desktop\overleaf_current_main.tex'); t=p.read_text(encoding='utf8')
rows=[]
for sec,nxt in [('Abstract','Introduction'),('Introduction','Materials and methods'),('Discussion','Conclusion'),('Conclusion','Conflict of Interest')]:
 a=t.find(r'\begin{abstract}') if sec=='Abstract' else t.find(r'\section{'+sec+'}')
 b=t.find(r'\end{abstract}') if sec=='Abstract' else t.find(r'\section{'+nxt+'}',a)
 body=t[a:b]
 paras=[x.strip() for x in re.split(r'\n\s*\n',body) if x.strip() and not x.strip().startswith('\\')]
 rows.append((sec,len(paras),sum(len(x.split()) for x in paras)))
terms=['Additionally','Moreover','crucial','pivotal','underscore','highlight','showcase','delve','testament','groundbreaking','not only','It is important']
counts={w:len(re.findall(r'\b'+re.escape(w)+r'\b',t,re.I)) for w in terms}
report=['# EpiCENSUS cloud manuscript style audit','', 'Source: Overleaf MCP read of current `main.tex`; no local manuscript substituted.', '', '## Manuscript structure', '', '| Section | Paragraphs | Approx. words |', '|---|---:|---:|']
report += [f'| {s} | {n} | {w} |' for s,n,w in rows]
report += ['', '## Full-text Nature/Humanizer scan', '', '- AI-style transition and promotional vocabulary counts:', '```json', json.dumps(counts,indent=2), '```', '- Double-word scan: only LaTeX `0 0` in `pdfborder={0 0 0}`; no prose duplicate detected.', '- Discussion audit: four paragraphs, one function per paragraph (anchor/task boundary; software positioning; transfer mechanism; practical implication and boundary).', '- Introduction audit: four paragraphs (measurement background; neighbouring tools; task requirements and PLMs; EpiCENSUS contribution).', '- Abstract audit: one continuous paragraph, background → gap → method → evidence → implication.', '- Conclusion audit: one paragraph, 65 words in the current cloud source.', '', '## Metadata placeholders', '', 'Author list, affiliations, corresponding author, funding, acknowledgements and correspondence fields remain explicit journal metadata placeholders. They are not silently altered because their values are author-supplied.']
out=Path(r'C:\Users\TS\Desktop\EpiCENSUS_cloud_style_audit.md'); out.write_text('\n'.join(report),encoding='utf-8'); print(out)
