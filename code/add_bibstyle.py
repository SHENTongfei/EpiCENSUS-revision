# -*- coding: utf-8 -*-
p = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\main.tex'
t = open(p, encoding='utf-8').read()
if '\\bibliographystyle' not in t:
    # insert before \bibliography{references}
    i = t.find('\\bibliography{references}')
    if i >= 0:
        t = t[:i] + '\\bibliographystyle{Frontiers-Harvard}\n' + t[i:]
        open(p, 'w', encoding='utf-8').write(t)
        print('inserted bibliographystyle at', i)
    else:
        print('no bibliography found')
else:
    print('style already present')