# -*- coding: utf-8 -*-
import shutil, os
src = r'C:\Users\TS\Downloads\EpiCENSUS_tpl'
dst = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers'
os.makedirs(dst, exist_ok=True)
for fn in ['FrontiersinHarvard.cls','Frontiers-Harvard.bst',
           'logo1.eps','logo1.pdf','logo2.eps','logo2.pdf',
           'logos.eps','logos.pdf','YM-logo.eps','YM-logo.pdf']:
    sp = os.path.join(src, fn)
    dp = os.path.join(dst, fn)
    if os.path.exists(sp):
        shutil.copy(sp, dp)
        print('copied', fn)
    else:
        print('MISSING src', fn)
print('\n--- dst contents ---')
for f in sorted(os.listdir(dst)):
    print(' ', f, os.path.getsize(os.path.join(dst,f)))