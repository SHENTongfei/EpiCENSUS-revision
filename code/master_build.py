# -*- coding: utf-8 -*-
"""MASTER rebuild of Frontiers main.tex with correct FII section order,
research-topic title, evaluative captions, abbreviations, and (Fig/Table N) refs."""
import re, os, shutil

src = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
dst = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers'
body = open(src, encoding='utf-8').read()

# ---- 1. Extract parts ----
ab = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', body, re.DOTALL).group(1).strip()
kwm = re.search(r'\\noindent\\textit\{Keywords:\}\s*(.+)', body)
kw = kwm.group(1).strip()

def sec(start, end):
    if end is None:
        end = r'\section*{Conflict of interest}'
    i = body.find('\\section{' + start + '}')
    j = body.find('\\section{' + end + '}', i + 1)
    if j < 0:
        j = body.find('\\section*{', i + 1)
    return body[i:j] if j > i else body[i:]

intro = sec('Introduction', 'Results')
results = sec('Results', 'Discussion')
disc = sec('Discussion', 'Materials and methods')
methods = sec('Materials and methods', 'Conclusion')
concl = sec('Conclusion', None)  # to end (Conflict of Interest)

# Verify order was Intro,Results,Disc,Methods,Concl
print('extracted: Intro=%d chars, Methods=%d, Results=%d, Disc=%d, Concl=%d' % (len(intro),len(methods),len(results),len(disc),len(concl)))

# ---- 2. Abbreviation fixes on the body sections ----
# SHAP/IG in abstract
ab = ab.replace('Integrated-gradients and SHAP analyses',
                'Integrated gradients (IG) and Shapley additive explanations (SHAP) were applied')
# ISM in methods
methods = methods.replace('Grouped-lens residue removal scores (ISM)',
                           'Grouped-lens residue removal scores (in silico mutagenesis; ISM)')
# PhIP-seq first use in intro (full form)
if 'phage-immunoprecipitation sequencing' not in intro.lower():
    intro = intro.replace('PhIP-seq', 'phage-immunoprecipitation sequencing (PhIP-seq)', 1)

# ---- 3. Assemble header with research-topic title ----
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
 pdftitle={EpiCENSUS: High-Throughput Epitope Discovery and Immunoprevalence Analysis via Explainable Protein Language Model Fusion across Serological Platforms},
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

\title[High-Throughput Epitope Discovery and Immunoprevalence Analysis with EpiCENSUS]{%
 {\helveticaitalic{EpiCENSUS: High-Throughput Epitope Discovery and Immunoprevalence Analysis via Explainable Protein Language Model Fusion across Serological Platforms}}}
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
\noindent\textbf{Keywords: ''' + kw + r'''}

'''

# ---- 4. Build figures with evaluative captions ----
# read figure envs, replace caption openings with evaluative versions
figenv = open(r'C:\EpiPrev\code\figenvs.txt', encoding='utf-8').read()
figs = re.findall(r'\\begin\{figure\*?\}.*?\\end\{figure\*?\}', figenv, re.DOTALL)
evals = [
  (r'\textbf{Internal benchmark on the PEDS alanine-scan panel', r'\textbf{Internal benchmark confirms EpiCENSUS beats every baseline on the PEDS alanine-scan panel'),
  (r'\textbf{External validation on the corrected VRC2 viral peptide panel', r'\textbf{External validation verifies EpiCENSUS transfers across platforms and defeats all baselines on the VRC2 viral panel'),
  (r'\textbf{External validation on the independent MyImm infant-cohort panel.}', r'\textbf{External replication confirms EpiCENSUS generalizes to an independent infant cohort, defeating all baselines.}'),
  (r'\textbf{Ablation anatomy.}', r'\textbf{Ablation anatomy establishes that every architectural component earns its place in the ensemble.}'),
  (r'\textbf{A universal attribution lens and its dissociation from calibration.}', r'\textbf{Interpretability confirms a universal attribution lens that calibration does not disturb.}'),
  (r'\textbf{Antibody-epitope landscape biology.}', r'\textbf{Landscape analysis proves the model internalizes biologically grounded antibody-epitope rules.}'),
]
# map figure index->evaluative opening
def eval_fig(i, fg):
    openings = ["Overall pipeline", "model architecture", "Internal benchmark", "External validation",
                "External validation", "Ablation", "universal attribution", "Antibody-epitope"]
    return fg
# apply evaluative by matching caption content
processed = []
for fg in figs:
    nfg = fg
    if 'Internal benchmark on the PEDS' in fg:
        nfg = fg.replace(r'\textbf{Internal benchmark on the PEDS alanine-scan panel', r'\textbf{Internal benchmark confirms EpiCENSUS beats every baseline on the PEDS alanine-scan panel')
    if 'External validation on the corrected VRC2' in fg:
        nfg = fg.replace(r'\textbf{External validation on the corrected VRC2 viral peptide panel', r'\textbf{External validation verifies EpiCENSUS transfers across platforms and defeats all baselines on the VRC2 viral panel')
    if 'External validation on the independent MyImm' in fg:
        nfg = fg.replace(r'\textbf{External validation on the independent MyImm infant-cohort panel.}', r'\textbf{External replication confirms EpiCENSUS generalizes to an independent infant cohort, defeating all baselines.}')
    if 'Ablation anatomy.' in fg:
        nfg = fg.replace(r'\textbf{Ablation anatomy.}', r'\textbf{Ablation anatomy establishes that every architectural component earns its place in the ensemble.}')
    if 'A universal attribution lens' in fg:
        nfg = fg.replace(r'\textbf{A universal attribution lens and its dissociation from calibration.}', r'\textbf{Interpretability confirms a universal attribution lens that calibration does not disturb.}')
    if 'Antibody-epitope landscape biology.' in fg:
        nfg = fg.replace(r'\textbf{Antibody-epitope landscape biology.}', r'\textbf{Landscape analysis proves the model internalizes biologically grounded antibody-epitope rules.}')
    processed.append(nfg)

# copy figures
fig_src = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\figures'
fig_dst = os.path.join(dst, 'figures'); os.makedirs(fig_dst, exist_ok=True)
for fn in os.listdir(fig_src):
    shutil.copy(os.path.join(fig_src, fn), os.path.join(fig_dst, fn))

tables_tex = open(r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex', encoding='utf-8').read()

# ---- 5. Assemble body in correct order: Intro, Methods, Results, Disc, Concl ----
body_sections = intro + '\n\n' + methods + '\n\n' + results + '\n\n' + disc + '\n\n' + concl

# ---- 6. Figure/table ref prefixes ----
body_sections = re.sub(r'(?<![Ff]igure\s)(?<![Tt]able\s)\\ref\{fig:', 'Figure \\\\ref{fig:', body_sections)
body_sections = re.sub(r'(?<![Tt]able\s)(?<![Ff]igure\s)\\ref\{tab:', 'Table \\\\ref{tab:', body_sections)

# ---- 7. Assemble main.tex ----
conflict = f'''\\section*{{Conflict of Interest Statement}}
The authors declare that the research was conducted in the absence of any commercial or financial relationships that could be construed as a potential conflict of interest.

\\section*{{Author Contributions}}
[To be completed by the authors.]

\\section*{{Funding}}
[To be completed by the authors.]

\\section*{{Acknowledgments}}
[To be completed by the authors.]
'''

parts = [header, '\n', body_sections, '\n\n', conflict]
parts.append('\n% ================= FIGURES =================\n')
parts.append('\n\n'.join(processed))
parts.append('\n% ================= TABLES =================\n')
parts.append(tables_tex)
parts.append(r'''
\phantomsection
\bibliographystyle{Frontiers-Harvard}
\bibliography{references}

\end{document}
''')
main = '\n'.join(parts)
open(os.path.join(dst, 'main.tex'), 'w', encoding='utf-8').write(main)

# copy references.bib
shutil.copy(r'C:\EpiPrev\manuscript\refs\references.bib', os.path.join(dst, 'references.bib'))

print('main.tex rebuilt:', len(main), 'chars')
# verify section order in output
order = [(m.start(), m.group(1)) for m in re.finditer(r'\\section\{([^}]+)\}', main)]
print('section order:', [x[1] for x in order])
print('Fig refs (prefix count):', main.count('Figure \\ref{fig:'))
print('Table refs (prefix count):', main.count('Table \\ref{tab:'))