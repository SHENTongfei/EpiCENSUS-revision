# -*- coding: utf-8 -*-
"""Probe: do PEDS numeric prefixes map to GPD uvig ids? Save mapping if yes."""
import csv

peds = []
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    peds.append(row[0].split("_")[0])
peds_set = set(peds)

g = {}
g2 = open(r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/GPD_annotation_pilotphages.csv", encoding="utf-8")
rg = csv.reader(g2); gh = next(rg)
for row in rg:
    if row:
        g[row[0]] = row
nums = set(x.replace("uvig_", "") for x in g)
inter = peds_set & nums
print("PEDS prefixes:", len(peds_set), " GPD pilot:", len(g), " intersect:", len(inter))
print("sample intersect:", sorted(inter)[:12])

# also check BLAST annotation ids
b = set()
b2 = open(r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data/pilotphages_blast_annotation.csv", encoding="utf-8")
rb = csv.reader(b2); next(rb)
for row in rb:
    if row: b.add(row[0].replace("uvig_", ""))
inter_b = peds_set & b
print("BLAST-anno intersect:", len(inter_b))

# save mapping for intersect
mapped = {p: g.get("uvig_" + p) for p in inter}
import json
json.dump({k: v[:8] for k, v in list(mapped.items())[:5]}, open(r"C:/EpiPrev/logs/peds_gpd_sample.json", "w"))
print("WROTE sample json; mapped count:", len(mapped))
