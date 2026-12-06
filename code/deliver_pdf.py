# -*- coding: utf-8 -*-
import os, re
import shutil
# Verify working main.pdf is the polished version
work_pdf = r'C:\EpiPrev\manuscript\final_paper\main.pdf'
print('work main.pdf exists:', os.path.exists(work_pdf))
print('work main.pdf size MB:', round(os.path.getsize(work_pdf)/1e6,2) if os.path.exists(work_pdf) else 'n/a')
print('mtime:', os.path.getmtime(work_pdf) if os.path.exists(work_pdf) else 'n/a')

# Deliver to desktop as clean manuscript PDF
desk = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS'
dst = os.path.join(desk, 'EpiCENSUS_manuscript.preview.pdf')
shutil.copy(work_pdf, dst)
print('copied clean PDF to desktop preview name:', dst)

# Also copy final body as the manuscript body single version
shutil.copy(r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex',
            os.path.join(desk, 'manuscript_body.tex'))
print('copied manuscript_body.tex')
print('exists:', os.path.exists(dst), 'size MB:', round(os.path.getsize(dst)/1e6,2))