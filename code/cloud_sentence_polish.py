from pathlib import Path
import re,json
p=Path(r'C:\Users\TS\Desktop\overleaf_cloud_revised_main.tex')
t=p.read_text(encoding='utf8')
changes=[]
def R(old,new,tag):
 global t
 if old in t:
  t=t.replace(old,new)
  changes.append(tag)
# Confident / anti-defensive: active, bounded claims
R('These outputs do not share the label, unit or population target of antibody immunoprevalence:', 'These outputs address a different label, unit and population target from antibody immunoprevalence:', 'task-boundary-active')
R('The advance is therefore a defined and testable capability:', 'The resulting capability is specific and testable:', 'confident-anchor')
R('Their numerical gap reflects differences in prediction target, biological pathway, aggregation level and calibration, not an absence of value in the underlying tools.', 'Their numerical gap reflects differences in prediction target, biological pathway, aggregation level and calibration; it does not assess the tools against their intended objectives.', 'anti-defensive')
R('EpiCENSUS adds the missing cohort mapping by learning directly from donor reactivity and calibrating it to the target population.', 'EpiCENSUS learns the cohort mapping directly from donor reactivity and calibrates it to the target population.', 'active-contribution')
R('The transfer and ablation results support a modular interpretation.', 'Together, the transfer and ablation results define a modular architecture.', 'active-discussion')
R('The practical implication is a focused serosurveillance workflow in which sequence models prioritize peptides before laboratory measurement.', 'The framework supports a focused serosurveillance workflow: sequence models prioritize peptides before laboratory measurement.', 'practical-active')
R('The relevant boundary is that EpiCENSUS predicts cohort-relative reactivity measured with linear-peptide assays:', 'The present claim is limited to cohort-relative reactivity measured with linear-peptide assays:', 'boundary-precise')
# Nature polishing: trim repeated scaffolding and improve transitions
R('Here we introduce EpiCENSUS, an explainable sequence-to-cohort framework for peptide immunoprevalence (Figure \\ref{fig:fig1}). It combines', 'We introduce EpiCENSUS, an explainable sequence-to-cohort framework for peptide immunoprevalence (Figure \\ref{fig:fig1}) that combines', 'intro-flow')
R('The study makes four advances: it defines a leakage-aware grouped evaluation protocol; combines multi-scale PLM representations with a hybrid prediction head and no encoder retraining during transfer; evaluates within-segment antibody-prevalence landscapes and residue-level preferences; and identifies a stable attribution profile that separates the sequence-reading lens from the cohort-calibration subspace', 'The framework contributes four linked capabilities: leakage-aware grouped evaluation; multi-scale PLM fusion with transfer without encoder retraining; within-segment antibody-prevalence and residue-level analysis; and a stable attribution profile that separates the sequence-reading lens from the cohort-calibration subspace', 'intro-compression')
R('The paired tables therefore separate three questions that would otherwise be conflated:', 'Together, the two tables separate three questions:', 'table-transition')
R('These results establish a practical route from peptide sequence to population-level serological prioritization and support more focused, interpretable serosurveillance design.', 'These results connect peptide sequence to population-level serological prioritization and support focused, interpretable serosurveillance design.', 'abstract-tighten')
# Humanizer: remove formulaic / inflated wording
for old,new,tag in [
 ('It is therefore','Therefore','humanizer'),
 ('At the same time,','Meanwhile,','humanizer'),
 ('In this context,','Here,','humanizer'),
 ('This distinction also determines how','This distinction sets how','humanizer'),
 ('The resulting capability is specific and testable','This capability is specific and testable','humanizer'),
 ('partly distinct information','distinct information','humanizer'),
 ('useful molecular context','molecular context','humanizer')]:
 R(old,new,tag)
# Make terminology consistent
for old,new,tag in [
 ('population antibody immunoprevalence','population-level antibody immunoprevalence','term'),
 ('cohort immunoprevalence','cohort-level immunoprevalence','term')]:
 R(old,new,tag)
# remove accidental overrepeated double spaces outside latex commands
# preserve line structure
p.write_text(t,encoding='utf8')
Path(r'C:\Users\TS\Desktop\EpiCENSUS_sentence_polish_audit.json').write_text(json.dumps({'changes':changes,'count':len(changes)},indent=2),encoding='utf8')
print('changes',len(changes),changes)
