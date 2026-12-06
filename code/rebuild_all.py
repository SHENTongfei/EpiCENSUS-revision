# -*- coding: utf-8 -*-
"""END-TO-END deterministic rebuild of frontiers/main.tex from sources.
All fixes applied in one pass: order, title, abstract, inline figures/tables,
ref prefixes, height caps, evaluative captions, no duplication."""
import re, os, shutil

SRC_BODY = r'C:\EpiPrev\manuscript\final_paper\body_fixed_final.tex'
FIGENVS  = r'C:\EpiPrev\code\figenvs.txt'
TABLES   = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\tables.tex'
DST      = r'C:\Users\TS\Desktop\Frontiers_Immunology_Manuscript\EpiCENSUS\frontiers'

NEW_TITLE = 'EpiCENSUS: Explainable Deep Learning Fusion of Protein Language Models Deciphers Population-Level Antibody-Epitope Landscapes and Predicts Immunoprevalence across Serological Platforms'
NEW_RUNNING = 'EpiCENSUS decodes immunoprevalence from peptide sequence'

body = open(SRC_BODY, encoding='utf-8').read()

# ---------- extract parts (order-aware: source order is Intro,Results,Disc,Methods,Concl) ----------
ab = re.search(r'\\begin\{abstract\}(.*?)\\end\{abstract\}', body, re.DOTALL).group(1).strip()
kw = re.search(r'\\noindent\\textit\{Keywords:\}\s*(.+)', body).group(1).strip()

starts = {
    'intro':   body.find('\\section{Introduction}'),
    'results': body.find('\\section{Results}'),
    'disc':    body.find('\\section{Discussion}'),
    'methods': body.find('\\section{Materials and methods}'),
    'concl':   body.find('\\section{Conclusion}'),
    'END':     body.find('\\section*{Conflict of interest}'),
}
assert all(v > 0 for k, v in starts.items()), starts
bounds = sorted(starts.items(), key=lambda kv: kv[1])
segs = {}
for idx, (name, pos) in enumerate(bounds):
    nxt = bounds[idx + 1][1] if idx + 1 < len(bounds) else len(body)
    segs[name] = body[pos:nxt]
intro, results, disc, methods, concl = segs['intro'], segs['results'], segs['disc'], segs['methods'], segs['concl']

print('parts:', {k: len(v) for k, v in dict(intro=intro, methods=methods, results=results, disc=disc, concl=concl).items()})

# ---------- figure envs (complete, non-crossing) ----------
figsrc = open(FIGENVS, encoding='utf-8').read()
figs_raw = re.findall(r'\\begin\{figure\*?\}.*?\\end\{figure\*?\}', figsrc, re.DOTALL)
fig_by_label = {}
for fg in figs_raw:
    m = re.search(r'\\label\{(fig:fig\d)\}', fg)
    if m:
        fig_by_label[m.group(1)] = fg
assert len(fig_by_label) == 8, f'expected 8 figs, got {len(fig_by_label)}'

# evaluative caption openings
EVALS = [
    (r'\textbf{Internal benchmark on the PEDS alanine-scan panel', r'\textbf{Internal benchmark confirms EpiCENSUS beats every baseline on the PEDS alanine-scan panel'),
    (r'\textbf{External validation on the corrected VRC2 viral peptide panel', r'\textbf{External validation verifies EpiCENSUS transfers across platforms and defeats all baselines on the VRC2 viral panel'),
    (r'\textbf{External validation on the independent MyImm infant-cohort panel.}', r'\textbf{External replication confirms EpiCENSUS generalizes to an independent infant cohort, defeating all baselines.}'),
    (r'\textbf{Ablation anatomy.}', r'\textbf{Ablation anatomy establishes that every architectural component earns its place in the ensemble.}'),
    (r'\textbf{A universal attribution lens and its dissociation from calibration.}', r'\textbf{Interpretability confirms a universal attribution lens that calibration does not disturb.}'),
    (r'\textbf{Antibody-epitope landscape biology.}', r'\textbf{Landscape analysis proves the model internalizes biologically grounded antibody-epitope rules.}'),
]
def prep_env(env):
    e = env.replace('\\begin{figure}[h]', '\\begin{figure}[!htbp]').replace('\\begin{figure*}[h]', '\\begin{figure*}[!htbp]')
    for old, new in EVALS:
        if old in e:
            e = e.replace(old, new)
    return e

figs = {k: prep_env(v) for k, v in fig_by_label.items()}

# ---------- tables ----------
tables_tex = open(TABLES, encoding='utf-8').read()
tabs_raw = re.findall(r'\\begin\{table\}.*?\\end\{table\}', tables_tex, re.DOTALL)
tab_by_label = {}
for tb in tabs_raw:
    m = re.search(r'\\label\{(tab:[^}]+)\}', tb)
    if m:
        e = tb.replace('\\begin{table}[h]', '\\begin{table}[!htbp]')
        tab_by_label[m.group(1)] = e
assert len(tab_by_label) == 5, f'expected 5 tables, got {len(tab_by_label)}'

# ---------- header ----------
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
 pdftitle={''' + NEW_TITLE + r'''},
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

\title[''' + NEW_RUNNING + r''']{%
 {\helveticaitalic{''' + NEW_TITLE + r'''}}}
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

# ---------- insert floats into body ----------
def insert_float(t, anchor, env, after_heading=True):
    i = t.find(anchor)
    assert i >= 0, 'anchor missing: ' + anchor[:50]
    j = i + len(anchor)
    return t[:j] + '\n\n' + env + t[j:]

# figures: pipeline at END of intro segment (after all intro text); architecture in Methods; fig3-8 per section
intro = intro.rstrip() + '\n\n' + figs['fig:fig1']
methods = insert_float(methods, '\\subsection{Encoder stack and fused representation}', figs['fig:fig2'])
results = insert_float(results, '\\subsection{A segment-grouped benchmark resolves the true difficulty of immunoprevalence prediction}', figs['fig:fig3'])
results = insert_float(results, '\\subsection{Cross-platform transfer to an independent VirScan cohort}', figs['fig:fig4'])
results = insert_float(results, '\\subsection{Independent replication in an infant cohort}', figs['fig:fig5'])
results = insert_float(results, '\\subsection{Every component of the architecture earns its place}', figs['fig:fig6'])
results = insert_float(results, '\\subsection{A universal attribution lens that calibration does not touch}', figs['fig:fig7'])
results = insert_float(results, '\\subsection{The model internalizes experimentally defined antibody-epitope landscapes}', figs['fig:fig8'])

# tables
methods = insert_float(methods, '\\subsection{Cohorts, labels, and splits}', tab_by_label['tab:cohorts'])
results = insert_float(results, '\\subsection{A segment-grouped benchmark resolves the true difficulty of immunoprevalence prediction}', tab_by_label['tab:headline'])
results = insert_float(results, '\\subsection{Cross-platform transfer to an independent VirScan cohort}', tab_by_label['tab:baselines'])
results = insert_float(results, '\\subsection{Every component of the architecture earns its place}', tab_by_label['tab:ablations'])
results = insert_float(results, '\\subsection{Independent replication in an infant cohort}', tab_by_label['tab:genus'])

# note: fig3 + tab_headline share anchor -> headline inserted after fig3 (order: fig3 then table) OK
# baselines after fig4; genus inserted after 3.3 heading (after fig5 env, before text) OK

body_sections = intro + '\n\n' + methods + '\n\n' + results + '\n\n' + disc + '\n\n' + concl

# ref prefixes
body_sections = re.sub(r'(?<![A-Za-z])\\ref\{fig:', 'Figure \\\\ref{fig:', body_sections)
body_sections = re.sub(r'(?<![A-Za-z])\\ref\{tab:', 'Table \\\\ref{tab:', body_sections)
body_sections = re.sub(r'\(\s+Table ', '(Table ', body_sections)
body_sections = re.sub(r'\(\s+Figure ', '(Figure ', body_sections)

# ---------- footer ----------
footer = r'''
\section*{Conflict of Interest Statement}
The authors declare that the research was conducted in the absence of any commercial or financial relationships that could be construed as a potential conflict of interest.

\section*{Author Contributions}
[To be completed by the authors.]

\section*{Funding}
[To be completed by the authors.]

\section*{Acknowledgments}
[To be completed by the authors.]

\phantomsection
\bibliographystyle{Frontiers-Harvard}
\bibliography{references}

\end{document}
'''

main = header + '\n' + body_sections + '\n' + footer
out = os.path.join(DST, 'main.tex')
open(out, 'w', encoding='utf-8').write(main)
shutil.copy(r'C:\EpiPrev\manuscript\refs\references.bib', os.path.join(DST, 'references.bib'))

# ---------- verify ----------
order = [m.group(1) for m in re.finditer(r'\\label\{(fig:fig\d)\}', main)]
print('fig label order:', order)
print('fig count:', main.count(r'\begin{figure}'), '| tab count:', main.count(r'\begin{table}'))
labels = set(re.findall(r'\\label\{(tab:[^}]+)\}', main))
refs = set(re.findall(r'\\ref\{(tab:[^}]+)\}', main))
print('dangling tab refs:', sorted(refs - labels))
flabels = set(re.findall(r'\\label\{(fig:[^}]+)\}', main))
frefs = set(re.findall(r'\\ref\{(fig:[^}]+)\}', main))
print('dangling fig refs:', sorted(frefs - flabels))
print('main.tex written:', len(main), 'chars')