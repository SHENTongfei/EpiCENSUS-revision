# -*- coding: utf-8 -*-
"""pua: test whether raw PhIP-Seq FASTQ (SRA/ENA) is downloadable via proxy —
the gate for "process the data ourselves". Also locate the BioProject/SRA
accessions for the 3 maternal PhIP-Seq studies."""
import urllib.request, urllib.parse, json, re, time

PROXY = "http://127.0.0.1:1099"
def get(url, n=4, timeout=40, bin=False):
    for i in range(n):
        try:
            h = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
            o = urllib.request.build_opener(h); o.addheaders=[("User-Agent","Mozilla/5.0")]
            with o.open(url, timeout=timeout) as r:
                d = r.read()
                return d if bin else d.decode("utf-8","replace")
        except Exception as e:
            last=str(e)[:100]; time.sleep(2)
    return ("BINFAIL" if bin else "FAIL:")+last

out=[]
out.append("== SRA/ENA accessibility ==")
# ENA API search for the 3 studies by author/title keywords
for pm, q in [("39040054","HIV-exposed infants Dzanibe"), ("34931197","transplacental vaccine Gaw"), ("42617600","miscarriage Larman Elledge")]:
    url="https://www.ebi.ac.uk/ena/portal/api/search?result=read_run&query=%s&fields=study_accession,run_accession,experiment_title,fastq_bytes&format=json&limit=5" % urllib.parse.quote(q)
    r=get(url, n=3, timeout=40)
    out.append("ENA '%s': %s" % (q, (r[:260] if not r.startswith("FAIL") else r)))
# direct ENA reachability
r=get("https://www.ebi.ac.uk/ena/browser/api/xml/PRJNA123456", n=2, timeout=30)
out.append("ENA browser probe: %s" % (r[:120] if not r.startswith("FAIL") else r))
# SRA download endpoint test (small, FTP/HTTPS)
r=get("https://ftp.sra.ebi.ac.uk/vol1/", n=2, timeout=30)
out.append("ENA ftp root: %s" % (str(r)[:120] if not isinstance(r,str) or not r.startswith("FAIL") else r))
# NCBI SRA esearch for the studies
for pm in ["39040054","34931197"]:
    r=get("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=sra&term=%s&retmode=json" % pm, n=2, timeout=30)
    out.append("NCBI sra esearch %s: %s" % (pm, (r[:200] if not r.startswith("FAIL") else r)))
open(r"C:/EpiPrev/logs/sra_access.txt","w",encoding="utf-8").write("\n".join(out))
print("\n".join(out))