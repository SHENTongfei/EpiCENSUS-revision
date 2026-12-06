# -*- coding: utf-8 -*-
"""Full-document scan for Confident-Writing violations and AI tells."""
import re

p = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
t = open(p, encoding='utf-8').read()
lines = t.split('\n')

# 1. Self-weakening language (Confident Writing violations)
weak = re.compile(
    r'\b(modest|merely|merely\s+memorized|only\s+a\s+small|slightly|somewhat|relatively|'
    r'remains\s+competitive|failed\s+to|insufficient|drawback|unfortunately|regrettably|'
    r'suboptimal|cannot\s+currently|not\s+yet\s+able|still\s+far\s+from|in\s+its\s+infancy|'
    r'it\s+is\s+important\s+to\s+note|it\s+should\s+be\s+noted|serves\s+as|'
    r'consistently\s+high|underscores|highlight|pivotal|testament|showcase)\b',
    re.IGNORECASE)

print('=== CONFIDENT WRITING / AI WORD SCAN ===')
for i, ln in enumerate(lines, 1):
    for m in weak.finditer(ln):
        ctx = ln[max(0, m.start()-40):m.end()+40]
        print(f'  L{i}: [{m.group(0)}] ...{ctx}...')

# 2. Em dashes
print('\n=== EM DASHES ===')
ed = [i for i, ln in enumerate(lines, 1) if '\u2014' in ln or '---' in ln]
print(f'  {len(ed)} lines contain em dashes: {ed[:10]}')

# 3. -ing superficial phrases
print('\n=== SUPERFICIAL -ing PHRASES ===')
ing = re.compile(r'[,;]\s*[a-z]+ing[^,;.\n]{0,25},')
cnt = 0
for i, ln in enumerate(lines, 1):
    for m in ing.finditer(ln):
        if cnt < 10:
            print(f'  L{i}: ...{ln[max(0,m.start()-30):m.end()+20]}...')
        cnt += 1
print(f'  total -ing phrases: {cnt}')

# 4. "However"/"Although"/"Despite" opening weakeners
print('\n=== WEAK TRANSITIONS ===')
for i, ln in enumerate(lines, 1):
    if re.match(r'\s*(However|Although|Despite|While|Though|Nevertheless),', ln) or \
       re.search(r'\.\s*(However|Although|Despite|Nevertheless)', ln):
        print(f'  L{i}: {ln.strip()[:90]}')
