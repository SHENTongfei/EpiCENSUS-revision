# -*- coding: utf-8 -*-
"""pua: (1) get Cell Rep Med 2026 (42617600) data-availability + processed table;
(2) hunt for OTHER papers that deposit PROCESSED per-peptide PhIP-Seq
immunoprevalence/reactivity tables (GitHub/OSF/suppl), not raw SRA."""
import urllib.request, urllib.parse, json, re, time

PROXY = "http://127.0.0.1:1099"
def get(url, n=4, timeout=35):
    for i in range(n):
        try:
            h = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
            o = urllib.request.build_opener(h)
            o.addheaders=[("User-Agent","Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120")]
            with o.open(url, timeout=timeout) as r:
                return r.read().decode("utf-8","replace")
        except Exception as e:
            last=str(e)[:90]; time.sleep(2)
    return "FAIL:"+last

out=[]
out.append("===== Cell Rep Med 2026 (DOI 10.1016/j.xcrm.2026.102993) =====")
# PMC OA search
oa = get("https://www.ncbi.nlm.nih.gov/pmc/utils/oa/oa.fcgi?term=10.1016/j.xcrm.2026.102993")
out.append("PMC-OA: " + (oa[:200] if not oa.startswith("FAIL") else oa))
# Europe PMC search by DOI
eup = get("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={}&resultType=core&format=json".format(urllib.parse.quote('DOI:"10.1016/j.xcrm.2026.102993"')))
try:
    r = json.loads(eup)["resultList"]["result"]
    out.append("EUPMC result=%d" % len(r))
    if r:
        pmcid = r[0].get("pmcid",""); out.append("  PMCID=%s" % pmcid)
        if pmcid:
            fx = get("https://www.ebi.ac.uk/europepmc/webservices/rest/%s/fullTextXML" % pmcid)
            if not fx.startswith("FAIL"):
                low=fx.lower()
                for kw in ["data availability","data and code availability","deposited","sra","zenodo","osf","github","supplement"]:
                    i=low.find(kw)
                    if i>=0:
                        seg=re.sub(r"<[^>]+>"," ",fx[max(0,i-60):i+1300]); seg=" ".join(seg.split())
                        out.append("  [%s] %s"%(kw,seg[:600])); break
                sra=sorted(set(re.findall(r"[SDE]RP\d{6,}|PRJN[A-Z]A\d+|GSE\d+",fx)))
                out.append("  accessions: %s"%(sra[:15] or "none"))
            else:
                out.append("  eupmc fulltext: "+fx[:70])
except Exception as e:
    out.append("  eupmc err "+str(e)[:80])

out.append("===== Hunt: PhIP-Seq processed tables on OSF/GitHub =====")
# OSF search for PhIP-Seq / VirScan projects with files
q = urllib.parse.quote("phip-seq")
osf = get("https://api.osf.io/v2/nodes/?filter[title]=%s&page[size]=5" % q, n=2)
out.append("OSF nodes 'phip-seq': " + (osf[:250] if not osf.startswith("FAIL") else osf))
q2 = urllib.parse.quote("virscan")
osf2 = get("https://api.osf.io/v2/nodes/?filter[title]=%s&page[size]=5" % q2, n=2)
out.append("OSF nodes 'virscan': " + (osf2[:250] if not osf2.startswith("FAIL") else osf2))
open(r"C:/EpiPrev/logs/cellmed_probe.txt","w",encoding="utf-8").write("\n".join(out))
print("\n".join(out))