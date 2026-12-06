# -*- coding: utf-8 -*-
"""Fetch Data Availability for candidate-A papers via Europe PMC fulltext (proxy)."""
import urllib.request, json, re, time

PROXY = "http://127.0.0.1:1099"
def get(url, n=3):
    for i in range(n):
        try:
            h = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
            o = urllib.request.build_opener(h); o.addheaders=[("User-Agent","Mozilla/5.0")]
            with o.open(url, timeout=30) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:
            last = str(e)[:120]; time.sleep(1)
    return "FAIL:" + last

out = []
pmids = {"34931197": "transplacental mRNA vaccine (maternal)", 
         "39040054": "HIV-exposed infants iScience",
         "42617600": "Cell Rep Med 2026 maternal longitudinal"}
for pmid, note in pmids.items():
    out.append("== PMID %s (%s) ==" % (pmid, note))
    # Europe PMC fulltext XML
    url = "https://www.ebi.ac.uk/europepmc/webservices/rest/%s/fullTextXML" % pmid
    x = get(url)
    if x.startswith("FAIL"):
        out.append("  fulltextXML: " + x[:80])
        # fallback: efetch abstract
        a = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=%s&rettype=abstract&retmode=text" % pmid)
        out.append("  abstract/DA: " + a[:600].replace("\n"," "))
        continue
    # extract data availability section
    low = x.lower()
    for kw in ["data availability", "data and code availability", "supplementary", "sra accession", "zenodo", "osf", "github", "deposited"]:
        i = low.find(kw)
        if i >= 0:
            seg = re.sub(r"<[^>]+>", " ", x[max(0,i-50):i+900])
            seg = " ".join(seg.split())
            out.append("  [%s] %s" % (kw, seg[:400])); break
    # SRA accessions anywhere
    sra = set(re.findall(r"[SDE]RP\d{6,}|PRJN[A-Z]A\d+|GSE\d+", x))
    out.append("  accession hits: %s" % (sorted(sra)[:8]))
open(r"C:/EpiPrev/logs/candA_dataavail.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))