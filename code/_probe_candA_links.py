# -*- coding: utf-8 -*-
"""pua: eliminate data-availability risk for Candidate A. Multi-route probe of
the 3 papers' deposited processed data (Crossref/NCBI/PMC). Try to find a
DIRECTLY downloadable per-peptide reactivity table (not raw SRA)."""
import urllib.request, urllib.parse, json, re, time

PROXY = "http://127.0.0.1:1099"
def get(url, n=3, timeout=30):
    for i in range(n):
        try:
            h = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
            o = urllib.request.build_opener(h); o.addheaders=[("User-Agent","Mozilla/5.0 (X11; Linux x86_64)")]
            with o.open(url, timeout=timeout) as r:
                return r.read().decode("utf-8","replace")
        except Exception as e:
            last = str(e)[:110]; time.sleep(1.5)
    return "FAIL:" + last

out = []
papers = [
    ("34931197", "Nat Commun 2022 transplacental mRNA vaccine"),
    ("39040054", "iScience 2024 HIV-exposed infants"),
    ("42617600", "Cell Rep Med 2026 miscarriage PhIP-Seq"),
]
for pmid, note in papers:
    out.append("====== PMID %s = %s ======" % (pmid, note))
    # 1. Crossref via Europe PMC article meta (get DOI)
    xml = get("https://www.ebi.ac.uk/europepmc/webservices/rest/%s/fullTextXML" % pmid) if False else None
    meta = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:%s&resultType=core&format=json" % pmid)
    doi = ""
    try:
        m = json.loads(meta)
        r = m["resultList"]["result"][0]
        doi = r.get("doi", ""); pmcid = r.get("pmcid", "")
        out.append("  DOI=%s PMC=%s" % (doi, pmcid))
    except Exception as e:
        out.append("  eupmc meta err: %s" % str(e)[:80])
    # 2. Crossref for data/links
    if doi:
        cr = get("https://api.crossref.org/works/%s" % urllib.parse.quote(doi), n=2)
        if cr.startswith("FAIL"):
            out.append("  crossref: " + cr[:80])
        else:
            try:
                cj = json.loads(cr)["message"]
                links = []
                if "link" in cj:
                    for l in cj["link"]: links.append(l.get("URL", ""))
                out.append("  crossref links: %s" % (links[:6] or "none"))
                # has-archive / relation
                rel = cj.get("relation", {}); 
                for k in ("has-preprint","cites"): 
                    if k in rel: out.append("    rel %s: %d entries" % (k, len(rel[k])))
            except Exception as e:
                out.append("  crossref parse err: %s" % str(e)[:80])
    # 3. Try NCBI efetch XML for data-availability tail / grants (may include data links)
    ef = get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=%s&rettype=xml&retmode=xml" % pmid, n=2)
    if not ef.startswith("FAIL"):
        for kw in ["DataAvail", "data availability", "Data Availability", "http", "SRA", "GEO", "OSF", "github"]:
            i = ef.lower().find(kw.lower())
            if i >= 0:
                seg = " ".join(ef[max(0,i-40):i+400].split())
                out.append("  [%s] %s" % (kw, seg[:300])); break
open(r"C:/EpiPrev/logs/candA_links.txt","w",encoding="utf-8").write("\n".join(out))
print("\n".join(out))