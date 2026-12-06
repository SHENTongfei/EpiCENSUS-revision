# -*- coding: utf-8 -*-
with open(r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex', 'r', encoding='utf-8') as f:
    text = f.read()

# Methods section
m_start = text.find(r'\section{Materials and methods}')
m_end = text.find(r'\section{Conclusion}')
methods = text[m_start:m_end] if m_end > 0 else text[m_start:]

with open(r'C:\EpiPrev\code\methods_out.txt', 'w', encoding='utf-8') as f:
    f.write(methods)

# Conclusion section
c_start = text.find(r'\section{Conclusion}')
concl = text[c_start:] if c_start >= 0 else ''
with open(r'C:\EpiPrev\code\concl_out.txt', 'w', encoding='utf-8') as f:
    f.write(concl)

print(f'Methods: {len(methods)} chars', flush=True)
print(f'Conclusion: {len(concl)} chars', flush=True)
