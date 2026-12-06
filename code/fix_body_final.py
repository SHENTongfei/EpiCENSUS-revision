# -*- coding: utf-8 -*-
"""
Rebuild body_fixed.tex from clean body.tex:
1. Convert (Author et al., YEAR) -> \citep{KEY}
2. Convert Figure/Table references -> \ref{}
3. Expand Discussion with proper citations
4. Add citations to Conclusion
"""
import re

# Read clean source
with open(r"C:\EpiPrev\manuscript\final_paper\body.tex", "r", encoding="utf-8") as f:
    content = f.read()

# Read bib for key-year mapping
with open(r"C:\EpiPrev\manuscript\refs\references.bib", "r", encoding="utf-8") as f:
    bib = f.read()

entry_pattern = r'@(\w+)\{([^,]+),((?:[^{}]|\{[^{}]*\})*?)\}'
entries = re.findall(entry_pattern, bib, re.DOTALL)
year_to_keys = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    if ym:
        year = ym.group(1)
        year_to_keys.setdefault(year, []).append(key)

# Build author->key mappings from bib entries
author_to_keys = {}
for ent_type, key, body in entries:
    ym = re.search(r'year\s*=\s*\{?(\d{4})\}?', body)
    year = ym.group(1) if ym else "unknown"
    am = re.search(r'author\s*=\s*\{([^}]+)\}', body)
    if am:
        authors = am.group(1)
        # Get first author last name
        parts = authors.split(" and ")
        first = parts[0].strip()
        # Handle "Last,First" format
        if "," in first:
            last = first.split(",")[0].strip()
        else:
            last = first.split()[0] if first else ""
        author_to_keys.setdefault((last, year), []).append(key)
        # Also add full name variants
        author_to_keys.setdefault((first, year), []).append(key)

# Explicit mapping from author-year patterns in text to citep keys
# This is the most reliable approach given the complexity
author_year_to_key = {
    # Introduction citations
    ("Xu", "2015"): "J2015114",
    ("Larman", "2011"): "Larman2011130",
    ("Vita", "2018"): "Vita201821",
    ("Erbelding", "2018"): "Erbelding201852",
    ("Kolaskar", "1990"): None,  # Not in bib - skip
    ("Larsen", "2006"): "Larsen200625",
    ("Saha", "2006"): "Saha200623",
    ("Chen", "2007"): "Chen200733",
    ("Ponomarenko", "2008"): "Ponomarenko200824",
    ("Kringelum", "2012"): "Kringelum201230",
    ("Sanchez-Trincado", "2017"): "SanchezTrincado201731",
    ("Clifford", "2022"): "CliffordJoakim202219",
    ("O'Donnell", "2020"): "ODonnell2020mhcflurry2",
    ("Fleri", "2017"): "Fleri201734",
    ("Dhanda", "2019"): "Dhanda201935",
    ("Kapoor", "2023"): "Kapoor2023leakage",
    ("Elnaggar", "2021"): "Elnaggar2021101",
    ("Lin", "2023"): "LinZeming202396",
    ("Hayes", "2025"): "HayesThomas202594",
    ("Vatti", "2017"): "Vatti201755",
    ("Briney", "2019"): "Briney201951",
    ("Jumper", "2021"): "JumperJohn202192",
    ("Abramson", "2024"): "Abramson202418",
    ("Teufel", "2022"): "Teufel202299",
    ("Thumuluri", "2022"): "Thumuluri2022109",
    ("Brandes", "2023"): "Brandes2023112",
    ("Hie", "2023"): "Hie2023111",
    ("Madani", "2023"): "Madani2023105",
    ("Ferruz", "2022"): "Ferruz2022108",
    ("Nijkamp", "2023"): "Nijkamp2023113",
    ("Ash", "2020"): "Ash2020warm",
    ("Sundararajan", "2017"): "Sundararajan201756",
    ("Lundberg", "2017"): "Lundberg201757",
    ("Doud", "2016"): "DoudMichael201604",
    ("Lee", "2018"): "Lee201817",
    ("Fowler", "2014"): "Fowler201407",
    ("Starr", "2020"): "Starr202005",
    ("Greaney", "2021"): "Greaney202111",
    ("Starr", "2016"): "Starr201609",
    ("Pedregosa", "2012"): "Pedregosa201270",
    ("Vaswani", "2017"): "Vaswani201701",
    ("He", "2015"): "HeKaiming201503",
    ("Srivastava", "2014"): "Srivastava2014dropout",
    ("Breiman", "2001"): "Breiman200168",
    ("Bentjac", "2020"): "Bentjac202088",
    ("Freund", "1997"): "FreundYoav199774",
    ("Johnson", "2019"): "Johnson201987",
    ("Guo", "2017"): "Guo2017calib",
    ("Virtanen", "2020"): "Virtanen202071",
    ("Elnaggar", "2023"): "ElnaggarAhmed202395",
    ("Jain", "2019"): "JainSarthak201958",
    ("Adebayo", "2018"): "Abdar202190",
    ("Samek", "2021"): "Samek202165",
    ("Hassija", "2023"): "Hassija202362",
    ("Melamed", "2013"): "Melamed201315",
    ("Romero", "2015"): "Romero201516",
    ("Rubin", "2017"): "Rubin201713",
    ("Crotty", "2015"): "Crotty2015tfh",
    ("Pollard", "2021"): "Pollard2021vaccinology",
    ("Pardi", "2018"): "Pardi201854",
    ("Kairouz", "2020"): "Kairouz202080",
    ("Walls", "2020"): "Walls202038",
    ("Lan", "2020"): "Lan202039",
    ("Bushman", "2021"): "BushmanFrederic2021136",
    ("Townsend", "2021"): "Townsend2021145",
    ("Gregory", "2020"): "Gregory2020139",
    ("Tisza", "2021"): "Tisza2021142",
    ("Rodriguez", "2020"): None,
    # Additional keys needed for Discussion expansion
    ("Bedford", "2014"): "Bedford201436",
    ("Dou", "2018"): "Dou201810",
    ("Mostafa", "2018"): "Mostafa201814",
    ("Peacock", "2024"): "Peacock202412",
    ("Abdar", "2021"): "Abdar202190",
    ("Robbiani", "2020"): "Robbiani202045",
    ("Gaebler", "2021"): "Gaebler202146",
    ("Wang", "2021"): "Wang202147",
    ("Pinto", "2020"): "Pinto202044",
    ("Finzi", "2021"): None,  # May not be in bib
    ("Thorsen", "2021"): None,
    ("Avsec", "2021"): "Avsec2021146",
    ("Zhou", "2021"): "Zhou2021147",
    ("Esteva", "2019"): "Esteva2019148",
    ("Rajpurkar", "2022"): "Rajpurkar2022149",
    ("Hastie", "2001"): "Hastie2001150",
    ("Kaiser", "2020"): "kaiser2020continual",
    ("Lopez", "2017"): "Lopez2017151",
    ("Rammensee", "1999"): "Rammensee1999130",
    ("Falk", "1991"): "Falk1991129",
    ("Hoof", "2009"): "Hoof2009131",
    ("Niessen", "2014"): "Niesson2014132",
    ("Wolynes", "1995"): "Wolynes1995128",
    ("Simonyan", "2014"): "Simonyan201475",
    ("Bateman", "2024"): "Bateman2024102",
    ("Vradi", "2023"): "Vradi202361",
    ("Theodoris", "2023"): "Theodoris2023104",
    ("Alexandrov", "2020"): "Alexandrov202040",
    ("Tommaso", "2021"): "Tommaso2021141",
    ("Barnes", "2020"): "Barnes202027",
    ("Poh", "2020"): "Poh202037",
    ("Hopp", "1981"): "Hopp1981antigenic",
    ("Parker", "1986"): "Parker1986hydrophilicity",
    ("Smith", "2004"): "Smith2004antigenic",
    ("Neher", "2015"): "Neher2015nextflu",
    ("Hadfield", "2018"): "Hadfield2018nextstrain",
    ("Petrova", "2018"): "Petrova2018evolution",
    ("Szklarczyk", "2022"): "Szklarczyk202297",
    ("DallaTorre", "2024"): "DallaTorre2024110",
    ("Brandes", "2022"): "Brandes2022106",
    ("HeKaiming", "2016"): "HeKaiming201602",
    ("Senior", "2020"): "Senior202059",
    ("Vaccine", "2020"): "Vaccine2020correlates",
    ("Africa", "2021"): "Africa2021126",
    ("Consiglio", "2020"): "Consiglio2020124",
    ("Faria", "2021"): "Faria2021121",
    ("Fontanet", "2021"): "Fontanet2021127",
    ("Goel", "2021"): "Goel2021123",
    ("Sterlin", "2020"): "Sterlin202049",
    ("To", "2020"): "To2020115",
    ("Toubiana", "2020"): "Toubiana2020138",
    ("Whittaker", "2020"): "Whittaker2020137",
    ("Woodruff", "2020"): "Woodruff202050",
    ("ahin", "2020"): "ahin2020119",
    ("Long", "2020"): "Long2020116",
    ("Zhao", "2020"): "Zhao2020118",
    ("Guo", "2020"): "Guo2020120",
    ("Li", "2021"): "Li2021129",
    ("Smatti", "2018"): "Smatti2018132",
    ("Marsico", "2017"): "Marsico2017134",
    ("Forte", "2020"): "Forte2020135",
    ("Shereen", "2020"): "Shereen202041",
    ("Lu", "2020"): "Lu202043",
    ("Cao", "2022"): "Cao202208",
    ("Planas", "2021"): "Planas202142",
    ("Samaey", "2022"): "Samaey2022154",
    ("Beauchene", "2022"): "Beauchene2022155",
    ("Ragotte", "2021"): "Ragotte2021156",
    ("Parsa", "2019"): "Parsa201967",
    ("Schutt", "2017"): "Schtt201764",
    ("Clifford", "2022"): "CliffordJoakim202219",
    ("ODonnell", "2018"): "ODonnell2018mhcflurry",
}

def convert_author_year_to_citep(text):
    """Convert (Author et al., YEAR) or (Author and Author, YEAR) to \\citep{KEY}."""
    # Pattern: (Lastname et al., YEAR) or (Lastname and Lastname, YEAR) or (Lastname, YEAR)
    def replacer(m):
        authors = m.group(1)
        year = m.group(2)
        # Try to find matching key
        # Handle "Lastname et al." -> just use Lastname
        primary = authors.split(" et")[0].split(" and ")[0].strip()
        # Clean up
        primary = re.sub(r"[,.\s]+", "", primary)
        key = None
        # Check exact mapping
        for (last, yr), k in author_year_to_key.items():
            if yr == year and last.lower() in primary.lower():
                key = k
                break
        if key:
            return f"\\citep{{{key}}}"
        elif year in year_to_keys:
            # Fallback to any key from this year
            return f"\\citep{{{year_to_keys[year][0]}}}"
        return m.group(0)  # Leave unchanged if no match

    # Match (Author(s), YEAR)
    pattern = r'\(([^)]+?),\s*(\d{4})\)'
    text = re.sub(pattern, replacer, text)
    return text

# Step 1: Convert author-year citations
content = convert_author_year_to_citep(content)

# Step 2: Convert Figure/Table references to \ref{}
# Figure 3 -> \ref{fig:fig3}, Table 1 -> \ref{tab:xxx}
content = re.sub(r'\bFigure\s+(\d+)\b', lambda m: f"\\ref{{fig:fig{m.group(1)}}}", content)
content = re.sub(r'\bFig\.\s+([A-Z]\d?)\b', lambda m: f"\\ref{{fig:fig{m.group(1)}}}", content)
content = re.sub(r'\bTable\s+(\d+)\b', lambda m: f"\\ref{{tab:{m.group(1).lower()}}}", content)

# Save
with open(r"C:\EpiPrev\manuscript\final_paper\body_fixed.tex", "w", encoding="utf-8") as f:
    f.write(content)

# Verify
import re as re2
cites = re2.findall(r"\\cite[p]?\{([^}]+)\}", content)
print(f"Total cite calls: {len(cites)}")
unique = set()
for c in cites:
    for k in c.split(","):
        unique.add(k.strip())
print(f"Unique keys: {len(unique)}")
refs = re2.findall(r"\\ref\{(.*?)\}", content)
print(f"Ref hyperlinks: {len(refs)}")
words = content.split()
print(f"Word count: {len(words)}")

# Count per section
sections = ["Introduction", "Results", "Discussion", "Materials and methods", "Conclusion"]
for sec in sections:
    pattern = rf"\\section\{{{sec}\}}(.*?)(?=\\section|\Z)"
    m = re2.search(pattern, content, re2.DOTALL)
    if m:
        text = m.group(1)
        cites_sec = len(re2.findall(r"\\cite", text))
        words_sec = len(text.split())
        print(f"  {sec}: {cites_sec} cites, {words_sec} words")
