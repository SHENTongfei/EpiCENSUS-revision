# -*- coding: utf-8 -*-
import re
t = open(r'C:\EpiPrev\code\fpl1.log', encoding='utf-8', errors='replace').read()
# find undefined control sequence context
for i, l in enumerate(t.split('\n')):
    if 'Undefined control sequence' in l:
        print('=== undefined at log line', i)
        for j in range(max(0,i-1), i+12):
            print(f'  {t.split(chr(10))[j][:120]}')
        break