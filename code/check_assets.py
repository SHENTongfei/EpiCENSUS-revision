# -*- coding: utf-8 -*-
import os
d = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers'
print('dir exists:', os.path.isdir(d))
if os.path.isdir(d):
    for f in sorted(os.listdir(d)):
        p = os.path.join(d, f)
        print(f'  {os.path.getsize(p):>9}  {f}')