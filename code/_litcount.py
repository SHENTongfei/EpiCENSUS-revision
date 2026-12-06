# -*- coding: utf-8 -*-
"""DSR Phase 6: count recent DL papers per candidate direction (PubMed esearch
via proxy) to find the blue-ocean one. Do it MYSELF, no subagent."""
import urllib.request, urllib.parse, json, time

PROXY = "http://127.0.0.1:1099"
def esearch(term, mindate="2022", maxdate="2026"):
    url = ("https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
           "?db=pubmed&retmode=json&term=%s&mindate=%s&maxdate=%s&datetype=pdat"
           % (urllib.parse.quote(term), mindate, maxdate))
    for i in range(3):
        try:
            h = urllib.request.ProxyHandler({"http": PROXY, "https": PROXY})
            o = urllib.request.build_opener(h); o.addheaders=[("User-Agent","Mozilla/5.0")]
            with o.open(url, timeout=30) as r:
                return json.loads(r.read())["esearchresult"]["count"]
        except Exception as e:
            time.sleep(1.5)
    return "ERR"

# directions and their "all papers" vs "DL papers" counts
directions = {
    "antimicrobial peptide activity DL": "antimicrobial peptide AND (deep learning OR neural)",
    "antimicrobial peptide (all)": "antimicrobial peptide",
    "DMS epitope/antibody binding DL": "antibody AND (deep mutational scanning OR escape) AND (deep learning OR transformer)",
    "antibody-antigen affinity DL": "antibody antigen binding affinity AND (deep learning OR language model)",
    "immunoprevalence/seroprevalence prediction": "seroprevalence AND (prediction OR machine learning OR deep learning)",
    "BCR immunoglobulin function DL": "B cell receptor repertoire AND (language model OR deep learning)",
    "neonatal/maternal antibody repertoire": "maternal OR neonatal antibody repertoire AND (sequencing OR language model)",
    "epitope immunoprevalence": "epitope AND immunoprevalence",
    "T cell epitope immunogenicity DL": "T cell epitope AND immunogenicity AND (deep learning OR transformer)",
    "VHH nanobody binding prediction": "nanobody AND binding AND (deep learning OR language model)",
}
out=[]
for label, term in directions.items():
    c = esearch(term)
    out.append("%-42s : %s" % (label, c))
    print("%-42s : %s" % (label, c))
    time.sleep(0.4)
open(r"C:/EpiPrev/logs/dsr_litcount.txt","w",encoding="utf-8").write("\n".join(out))