import re
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()
idx = text.find('section{Materials and methods}')
end = text.find('section{Conclusion}')
if idx >= 0 and end >= 0:
    methods = text[idx:end]
    cites = re.findall(r'\\citep\{[^}]+\}', methods)
    print(f'Methods citep: {len(cites)}')
    for c in cites:
        print(f'  {c}')
else:
    print('NOT FOUND')
