# -*- coding: utf-8 -*-
p = r'C:\Users\TS\.zcode\cli\memories\projects\default-b23481f95c9ab2fd\memory\MEMORY.md'
t = open(p, encoding='utf-8').read()
old = '- [EpiCENSUS稿件最终交付](epicensus-manuscript-final.md) — **ALL CHECKS PASS**: citep=133/unique=136/refs=54/eqs=12/invalid=0; DSR三轮全PASS/Nature Polishing+Humanize完成/PDF编译成功; 交付在桌面EpiCENSUS文件夹; 待用户: 改EpiPrev→EpiCENSUS(1处)/填作者贡献+资助/上传Overleaf'
new = '- [EpiCENSUS稿件最终交付](epicensus-manuscript-final.md) — **真实Frontiers模板编译成功**: EpiCENSUS_main.pdf 26页/0错/140引用; 5表6公式8图7167词符合真FII; Discussion重写8段+Confident Writing全文过一遍+修复`\\r\\r\\ref`/em dash/表格错位/`\\keyFont`; 待用户: 3条bib补journal(BushmanFrederic/CliffordJoakim/ElnaggarAhmed)/填作者贡献/换图1-2占位/传Overleaf; 真实模板在C:\\Users\\TS\\Downloads\\EpiCENSUS.zip勿打补丁'
if old in t:
    t = t.replace(old, new)
    open(p, 'w', encoding='utf-8').write(t)
    print('updated MEMORY.md line')
else:
    print('old line not found — checking for existing updated line')
    if '真实Frontiers模板编译成功' in t:
        print('already updated')
    else:
        print('could not find line to update')