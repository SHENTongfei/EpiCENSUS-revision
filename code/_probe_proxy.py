# -*- coding: utf-8 -*-
"""Proxy + data-availability probe for Candidate A (maternal-fetal PhIP-Seq).
Tests: (1) proxy 127.0.0.1:1099 reachability, (2) PubMed E-utilities to get
paper data links, (3) actual dataset URLs downloadability."""
import os, json, time, urllib.request, socket

PROXY = "http://127.0.0.1:1099"

def probe(url, timeout=25, use_proxy=True, n=3):
    for i in range(n):
        try:
            if use_proxy:
                handler = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
            else:
                handler = urllib.request.ProxyHandler({})
            opener = urllib.request.build_opener(handler)
            opener.addheaders = [("User-Agent", "Mozilla/5.0")]
            st = time.time()
            with opener.open(url, timeout=timeout) as r:
                data = r.read(2000)
                return ("OK", r.status, len(data), round(time.time()-st, 1), data[:120])
        except Exception as e:
            last = str(e)[:140]
            time.sleep(1)
    return ("FAIL", last, "", "", "")

out = []
out.append("== proxy probe ==")
out.append("proxy=%s -> %s" % (PROXY, str(probe("http://example.com"))))
out.append("pubmed esearch (PMID 34931197) -> %s" %
           str(probe("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id=34931197&retmode=json")))
out.append("pubmed raw -> %s" % str(probe("https://pubmed.ncbi.nlm.nih.gov/34931197/")))
out.append("zenodo -> %s" % str(probe("https://zenodo.org")))
out.append("osf -> %s" % str(probe("https://api.osf.io/v2/")))
out.append("who allergen -> %s" % str(probe("https://allergen.org/index.php")))
open(r"C:/EpiPrev/logs/proxy_probe.txt", "w", encoding="utf-8").write("\n".join(out))
print("\n".join(out))