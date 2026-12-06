# -*- coding: utf-8 -*-
"""PUA L1: sequence-level + ID-space audit to map PEDS segments -> taxa.
Scan ALL local Dolphyn data files for (a) exact/substring sequence matches of
the 544 wildtype seqs, (b) ID-space overlap with PEDS numeric prefixes."""
import os, csv, json, glob, warnings
warnings.filterwarnings("ignore")

DATA = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main/data"
SD = os.path.join(DATA, "SourceData")

# wildtype sequences (first wt row per prefix)
wt = {}
f = open(r"C:/EpiPrev/data/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    if len(parts) >= 3 and parts[1] == "wildtype":
        wt.setdefault(parts[0], parts[2])
print("wildtypes:", len(wt))
wtset = set(wt.values())
wtprefixes = set(wt.keys())

# (a) sequence match + (b) collect all id-like tokens per file
def scan_file(path, seq_cols_hint=None):
    hits = []
    ids_found = set()
    try:
        fh = open(path, encoding="utf-8", errors="replace")
        sample = fh.read(4000)
        fh.close()
        delim = "\t" if sample.count("\t") > sample.count(",") else ","
    except Exception as e:
        return None
    try:
        fh = open(path, encoding="utf-8", errors="replace")
        rdr = csv.reader(fh, delimiter=delim)
        rows = list(rdr)
        fh.close()
    except Exception:
        return None
    if not rows:
        return None
    header = rows[0]
    # find columns containing long AA-like strings and id-like columns
    body = rows[1:]
    def is_aa(s):
        return len(s) >= 25 and set(s.upper()) <= set("ACDEFGHIKLMNPQRSTVWY") and sum(c.isdigit() for c in s) == 0
    aa_cols = [j for j in range(len(header)) if body and sum(1 for rr in body[:50] if j < len(rr) and is_aa(rr[j])) > 10]
    hits_spec = []
    for i, rr in enumerate(body):
        for j in aa_cols:
            v = rr[j].upper()
            if v in wtset:
                hits.append({"row": i, "col": header[j] if j < len(header) else j, "seq_prefix": v[:20],
                             "row_full": rr[:14]})
                if len(hits) > 50:
                    break
        if len(hits) > 50:
            break
    return {"path": path, "delim": delim, "n_cols": len(header), "header": header[:30],
            "aa_cols": aa_cols, "seq_hits": hits, "n_rows": len(body)}

targets = sorted(glob.glob(os.path.join(DATA, "*.csv")) + glob.glob(os.path.join(DATA, "*.tsv")) +
                 glob.glob(os.path.join(SD, "*.csv")))
results = {}
for p in targets:
    info = scan_file(p)
    if info is None:
        continue
    results[os.path.basename(p)] = info
    tag = "HIT*" if info["seq_hits"] else ""
    print("%-28s rows=%-7d cols=%-3d aa_cols=%s %s" % (os.path.basename(p), info["n_rows"],
          info["n_cols"], info["aa_cols"], tag), flush=True)
    if info["seq_hits"]:
        for h in info["seq_hits"][:3]:
            print("    HIT:", json.dumps(h, default=str)[:400])

json.dump(results, open(r"C:/EpiPrev/logs/dolphyn_file_audit.json", "w"), indent=1, default=str)
print("WROTE dolphyn_file_audit.json")
