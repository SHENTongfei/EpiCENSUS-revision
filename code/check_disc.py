import re
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()
idx = text.find('The application horizon follows directly')
if idx >= 0:
    print(text[idx:idx+500])
else:
    print('NOT FOUND')
