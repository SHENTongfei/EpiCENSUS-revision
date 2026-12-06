# -*- coding: utf-8 -*-
"""Search DL innovation toolkit for applicable techniques for our task."""
import json

cat = json.load(open(r"C:/Users/TS/.agents/skills/dl-innovation-toolkit/technique_catalog.json", encoding="utf-8"))
print("type:", type(cat).__name__)

if isinstance(cat, list):
    items = cat
elif isinstance(cat, dict):
    for k in ["techniques","data","items"]:
        if k in cat: items = cat[k]; break
    else:
        items = list(cat.values())[0] if cat else []
else:
    items = []

print("total techniques:", len(items))
if items and isinstance(items[0], dict):
    keys = list(items[0].keys())
    print("keys:", keys[:10])
    # search for relevant categories
    cats = set()
    for it in items:
        c = it.get("category","")
        if c: cats.add(c)
    print("categories:", sorted(cats))
    # find high-novelty techniques for our task (sequence regression, transfer)
    print("\n== top techniques by novelty (sequence/peptide/transfer/attention/feature) ==")
    for it in sorted(items, key=lambda x: -x.get("novelty_score",0))[:30]:
        cat = it.get("category","")
        name = it.get("name", it.get("id",""))
        desc = it.get("description","")[:80]
        ns = it.get("novelty_score",0)
        print("  [%.1f] %-30s (%s) %s" % (ns, name, cat, desc))