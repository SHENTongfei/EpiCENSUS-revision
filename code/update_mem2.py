# -*- coding: utf-8 -*-
p = r'C:\Users\TS\.zcode\cli\memories\projects\default-b23481f95c9ab2fd\memory\epicensus-manuscript-final.md'
t = open(p, encoding='utf-8').read()
old = '**状态**: ✅ 27页/0错/0undefined/0bibtex警告/141唯一引用0无效/图注零溢出'
new = '''**状态**: ✅ 27页/0错/0undefined/0bibtex警告/141唯一引用0无效/图注零溢出

## 第二轮恶意审稿（复盘审计22条+句子级拷编36条）检修摘要
- 拼接病句（旧0.8306句与新Table3句焊接）→整段替换，旧数字清零
- MyImm最强基线纠正（logistic 0.8246→MLP 0.8474, +0.0123）；bootstrap句与seed句矛盾→中性化
- Fig5J→I、Fig7H→G、(Figure 1/2)硬编码→ref；eq:overlap段落§2.4→§2.8
- 风格犁地（长度内容不变）：悬垂修饰/逗号粘连/where→whereas/wins→excels/simultaneously冗余等36处
- 0.8314补入Results正文；ensemble重复句删并；结尾差异化(template→blueprint)
- 0.8832双重归属（scratch vs naive+shrink）数据如此，保留原文'''
if old in t:
    t = t.replace(old, new, 1)
    open(p, 'w', encoding='utf-8').write(t)
    print('memory updated')
else:
    print('anchor not found — appending')
    t += '\n\n## 第二轮恶意审稿检修摘要\n' + new.split('\n',1)[1] + '\n'
    open(p, 'w', encoding='utf-8').write(t)
    print('appended')
