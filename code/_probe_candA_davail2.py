# -*- coding: utf-8 -*-
"""pua: extract Data Availability of the 2 open-access candidate-A papers to
find a DIRECTLY downloadable processed peptide-reactivity table (not raw SRA)."""
import urllib.request, json, re, time

PROXY = "http://127.0.0.1:1099"
def get(url, n=4, timeout=35):
    for i in range(n):
        try:
            h = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
            o = urllib.request.build_opener(h); o.addheaders=[("User-Agent","Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36")]
            with o.open(url, timeout=timeout) as r:
                return r.read().decode("utf-8","replace")
        except Exception as e:
            last=str(e)[:100]; time.sleep(2)
    return "FAIL:"+last

out=[]
# 1. iScience 39040054 -> PMC11261148 -> Europe PMC fulltextXML (retry) + OA XML
for srcname, url in [
    ("eupmcXML(39040054)", "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11261148/fullTextXML"),
    ("ncbi_oa(39040054)", "https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?id=PMC11261148"),
]:
    x = get(url)
    if x.startswith("FAIL"):
        out.append("%s: %s" % (srcname, x[:80])); continue
    low = x.lower()
    out.append("== %s (len=%d) ==" % (srcname, len(x)))
    for kw in ["data availability", "data and code availability", "supplement", "sra", "geo", "osf", "github", "deposited", "available upon"]:
        i = low.find(kw)
        if i >= 0:
            seg = re.sub(r"<[^>]+>", " ", x[max(0,i-60):i+1100]); seg=" ".join(seg.split())
            out.append("  [%s] %s" % (kw, seg[:500])); break
    sra = sorted(set(re.findall(r"[SDE]RP\d{6,}|PRJN[A-Z]A\d+|GSE\d+|SRX\d+", x)))
    out.append("  accessions: %s" % (sra[:10] or "none"))
# 2. Cell Rep Med 42617600 (open access) - try EuropePMC fulltext via DOI/PMC
out.append("== Cell Rep Med 42617600 ==")
x = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:42617600&resultType=core&format=json")
try:
    pmcid = json.loads(x)["resultList"]["result"][0].get("pmcid","")
    out.append("  PMC=%s" % pmcid)
    if pmcid:
        fx = get("https://www.ebi.ac.uk/europepmc/webservices/rest/%s/fullTextXML" % pmcid)
        if not fx.startswith("FAIL"):
            low=fx.lower()
            for kw in ["data availability","data and code availability","sra","zenodo","osf","github","supplementary","available upon"]:
                i=low.find(kw)
                if i>=0:
                    seg=re.sub(r"<[^>]+>"," ",fx[max(0,i-60):i+1200]); seg=" ".join(seg.split())
                    out.append("  [%s] %s"%(kw,seg[:520])); break
            sra=sorted(set(re.findall(r"[SDE]RP\d{6,}|PRJN[A-Z]A\d+|GSE\d+",fx)))
            out.append("  accessions: %s"%(sra[:12] or "none"))
except Exception as e:
    out.append("  err "+str(e)[:80])
open(r"C:/EpiPrev/logs/candA_dataavail2.txt","w",encoding="utf-8").write("\n".join(out))
print("\n".join(out))