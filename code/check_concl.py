import re
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()
idx = text.find('section{Conclusion}')
end = text.find('section*{', idx)
if end < 0:
    end = len(text)
print(text[idx:end])
