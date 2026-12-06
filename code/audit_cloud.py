from pathlib import Path
import re,json
p=Path(r'C:\Users\TS\Desktop\overleaf_cloud_revised_main.tex'); t=p.read_text(encoding='utf8')
checks={}
for sec,nxt in [('Introduction','Materials and methods'),('Discussion','Conclusion')]:
 a=t.find(r'\section{'+sec+'}'); b=t.find(r'\section{'+nxt+'}',a); body=t[a:b]
 checks[sec+'_paragraphs']=len([x for x in re.split(r'\n\s*\n',body) if x.strip() and not x.lstrip().startswith('\\')])
checks['task_adjacent']=r'\label{tab:taskadjacent}' in t
checks['fig2_fixed']=r'width=0.92\textwidth,height=0.52\textheight,keepaspectratio]{figure2.png}' in t
checks['result_height_070']=t.count(r'height=0.70\textheight')
checks['bad_width_textwidth']='width=textwidth' in t
checks['title_full']='Explainable Protein Language Model Fusion' in t
checks['duplicate_phrase']=t.count('by comparison, the grouped-trained global model')
for w in ['Furthermore,','Moreover,','It is important to note','serves as a testament','delve into','pivotal','groundbreaking','tapestry','underscore']:
 checks['style_'+w]=len(re.findall(re.escape(w),t,re.I))
checks['double_words']=re.findall(r'\b(\w+) \1\b',t,re.I)
checks['placeholders']=re.findall(r'\[(?:Author|Affiliation|Corresponding|correspondence|To be completed)[^\]]*\]',t)
Path(r'C:\Users\TS\Desktop\EpiCENSUS_cloud_audit.json').write_text(json.dumps(checks,indent=2),encoding='utf8')
print(json.dumps(checks,indent=2))