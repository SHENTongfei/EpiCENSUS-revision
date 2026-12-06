from pathlib import Path
import re
p=Path('C:/Users/TS/Desktop/cloud_working_latest.tex'); t=p.read_text(encoding='utf8')
start=t.index(r'\begin{abstract}'); end=t.index(r'\bibliographystyle')
body=t[start:end]
chunks=re.split(r'(?<=[.!?])\s+',body)
rows=[]
for i,s in enumerate(chunks):
 s=s.strip().replace('\n',' ')
 if len(s)>35 and not s.startswith(('\\','%')) and not s.startswith(('Figure','Table')):
  rows.append((i,s))
print('sentence candidates',len(rows))
Path('C:/Users/TS/Desktop/EpiCENSUS_sentence_inventory.txt').write_text('\n'.join(f'{n}\t{s}' for n,s in rows),encoding='utf8')
print(rows[:5]); print(rows[-5:])