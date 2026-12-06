# -*- coding: utf-8 -*-
"""Build the complete Frontiers main.tex for EpiCENSUS from the template architecture."""
import re, os, shutil

dst = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers'
os.makedirs(dst, exist_ok=True)

# ---- 1. Read polished body ----
body = open(r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex', encoding='utf-8').read()

# extract abstract
ab = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', body, re.DOTALL).group(1).strip()
# extract keywords
kw = re.search(r'\\noindent\\textit\{Keywords:\}\s*(.+)', body).group(1).strip()
# extract body sections from Introduction to Conclusion
si = body.find('\\section{Introduction}')
sc = body.find('\\section{Conclusion}')
sections_body = body[si:sc].rstrip()
# conclusion
concl_start = body.find('\\section{Conclusion}')
# everything from Conclusion to Conflict of interest
cconfl = body.find('\\section*{Conflict of interest}')
conclusion = body[concl_start:cconfl].rstrip()

# ---- 2. Build header (Frontiers architecture) ----
header = r'''\documentclass[utf8]{FrontiersinHarvard}
\usepackage{url,hyperref,lineno,microtype,subcaption}
\usepackage[onehalfspacing]{setspace}
\usepackage[T1]{fontenc}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{multirow}
\usepackage{array}
\usepackage{pifont}
\usepackage{xcolor}

\hypersetup{
 colorlinks=true,
 linkcolor=blue,
 citecolor=blue,
 urlcolor=blue,
 pdfborder={0 0 0},
 pdftitle={EpiCENSUS: Explainable Protein Language Model Fusion Deciphers Population-Level Antibody-Epitope Landscapes across Serological Platforms},
}
\linenumbers

\def\firstAuthorLast{Author et~al.}
\def\Authors{[Author list to be completed]}
\def\Address{[Affiliations to be completed]}
\def\corrAuthor{[Corresponding author]}
\def\corrEmail{[correspondence email]}

\begin{document}
\onecolumn
\firstpage{1}

\title[EpiCENSUS: Population-Level Antibody-Epitope Landscapes from Sequence]{%
 {\helveticaitalic{EpiCENSUS: Explainable Protein Language Model Fusion Deciphers Population-Level Antibody-Epitope Landscapes across Serological Platforms}}}
\author[\firstAuthorLast ]{\Authors}
\address{}

\correspondance{
\noindent$^\dagger$These authors contributed equally to this work and should be considered co-first authors.
}
\extraAuth{}
\maketitle

\begin{abstract}
''' + ab + r'''
\end{abstract}

\tiny
\keyFont{Keywords: ''' + kw + r'''}

'''

# ---- 3. Build figures ----
# copy figures
fig_src = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\figures'
fig_dst = os.path.join(dst, 'figures')
os.makedirs(fig_dst, exist_ok=True)
for fn in os.listdir(fig_src):
    shutil.copy(os.path.join(fig_src, fn), os.path.join(fig_dst, fn))

# read figure environments from working main.tex
figenv = open(r'C:\EpiPrev\code\figenvs.txt', encoding='utf-8').read()
figures = re.findall(r'\\begin\{figure\*?\}.*?\\end\{figure\*?\}', figenv, re.DOTALL)

# ---- 4. Build tables block ----
# use the fixed desktop tables.tex
tables_tex = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex', encoding='utf-8').read()

# ---- 5. Assemble main.tex ----
parts = [header]
parts.append('\n' + sections_body + '\n')
parts.append('\n' + conclusion + '\n')

# Conflict/Contributions/Funding/Acknowledgments (Frontiers format)
parts.append(r'''
\section*{Conflict of Interest Statement}
The authors declare that the research was conducted in the absence of any commercial or financial relationships that could be construed as a potential conflict of interest.

\section*{Author Contributions}
[To be completed by the authors.]

\section*{Funding}
[To be completed by the authors.]

\section*{Acknowledgments}
[To be completed by the authors.]
''')

# Figures
parts.append('\n% ================= FIGURES =================\n')
figdefs = []
for fg in figures:
    # adapt includegraphics path and keep environment; ensure two-part caption
    figdefs.append(fg)
parts.append('\n\n'.join(figdefs))

# Tables
parts.append('\n% ================= TABLES =================\n')
parts.append(tables_tex)

# Bibliography
parts.append(r'''
\phantomsection
\bibliographystyle{Frontiers-Harvard}
\bibliography{references}

\end{document}
''')

main = '\n'.join(parts)
main_path = os.path.join(dst, 'main.tex')
open(main_path, 'w', encoding='utf-8').write(main)
print('main.tex written:', len(main), 'chars')

# ---- 6. copy references.bib ----
shutil.copy(r'C:\EpiPrev\manuscript\refs\references.bib', os.path.join(dst, 'references.bib'))
print('references.bib copied')
