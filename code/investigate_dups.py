# -*- coding: utf-8 -*-
"""Investigate duplicate sentences and undefined acronyms."""
import re, sys

path = r'C:\EpiPrev\manuscript\final_paper\body_fixed.tex'
with open(path, 'r', encoding='utf-8') as f:
    text = f.read()

out = []

# Check if PhIP-seq is defined
pip_idx = text.find('phage')
out.append(f'phage mentions: {text.count("phage")}')
if pip_idx >= 0:
    out.append(f'  Context: ...{text[max(0,pip_idx-30):pip_idx+100]}...')

# Check if SHAP is defined
shap_idx = text.find('SHAP')
shap_lower = text.find('shap')
out.append(f'\nSHAP mentions: {text.count("SHAP")}')
if shap_lower >= 0:
    idx = text.find('shap')
    out.append(f'  First shap at: {idx}')
    out.append(f'  Context: ...{text[max(0,idx-50):idx+150]}...')

# Check EF@10
ef_idx = text.find('enrichment')
out.append(f'\nenrichment mentions: {text.count("enrichment")}')
if ef_idx >= 0:
    idx = text.find('enrichment')
    out.append(f'  First enrichment at: {idx}')
    out.append(f'  Context: ...{text[max(0,idx-50):idx+200]}...')

# Check the "duplicate" sentences more carefully
sentences = text.split('. ')
dupes = []
seen = {}
for i, s in enumerate(sentences):
    key = s.strip().lower()[:120]
    if len(key) > 60 and key in seen:
        dupes.append((seen[key], i, s[:120]))
    else:
        seen[key] = i

out.append(f'\n=== Detailed duplicate analysis ({len(dupes)} pairs) ===')
for a, b, s in dupes[:10]:
    out.append(f'\nPair {a+1} ≈ {b+1}:')
    out.append(f'  A: {sentences[a][:150]}')
    out.append(f'  B: {sentences[b][:150]}')

# Check for exact duplicate paragraphs (the 171 segments paragraph appears twice)
paragraphs = text.split('\n\n')
para_seen = {}
para_dupes = []
for i, p in enumerate(paragraphs):
    key = p.strip()[:200]
    if key in para_seen and len(key) > 100:
        para_dupes.append((para_seen[key], i, key[:150]))
    else:
        para_seen[key] = i

out.append(f'\n=== Duplicate paragraphs ({len(para_dupes)} pairs) ===')
for a, b, p in para_dupes[:5]:
    out.append(f'\nPara {a+1} ≈ {b+1}:')
    out.append(f'  "{p}..."')

with open(r'C:\EpiPrev\code\dup_detail.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(out))
print('\n'.join(out))
