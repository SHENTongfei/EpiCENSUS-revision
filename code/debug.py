with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()
idx = text.find('segment-grouped evaluation exclusively')
if idx >= 0:
    print(repr(text[max(0,idx-50):idx+150]))
else:
    print('NOT FOUND')

# Check for Edberting typo
idx = text.find('Edberting')
print('Edberting found at:', idx)
idx = text.find('Erbelding')
print('Erbelding found at:', idx)
