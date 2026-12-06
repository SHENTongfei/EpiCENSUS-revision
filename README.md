# EpiCENSUS — Frontiers Major Revision Workspace

**Manuscript ID:** 2009787
**Journal:** Frontiers in Immunology — T Cell Biology
**Decision:** Major revision (both reviewers), interactive review activated 03 Dec 2026
**This repo is:** the complete, self-contained revision workspace for the incoming collaborator.

---

## 30-second orientation

1. Read **`HANDOFF.md`** first — it contains the state of the project, the division of labour, the execution order, and the full list of known problems.
2. Read **`docs/02_response_strategy.md`** — point-by-point plan for every reviewer comment.
3. Read **`docs/03_color_coding_guide.md`** — **mandatory** rules for what to colour and what NOT to colour.
4. Large data (embeddings, BepiPred cache, SHAP arrays) live in **GitHub Releases**, not in git. Run `bash scripts/fetch_release_assets.sh` to pull them.
5. Everything else is already in this repository: code, raw data, intermediates under 95 MB, result tables, predictions, manuscript source, figure files.

## Folder map

```
.
├── HANDOFF.md                  ← START HERE (master handoff)
├── README.md                   ← this file
├── docs/
│   ├── 01_reviewer_comments_verbatim.md
│   ├── 02_response_strategy.md
│   ├── 03_color_coding_guide.md        ← colour rules (manuscript + letter)
│   ├── 04_response_letter_template.md  ← empty template, ready to fill
│   ├── 05_experiment_todo.md           ← every runnable task + command
│   ├── 06_figure_redraw_spec.md
│   ├── 07_statistics_protocol.md
│   ├── 08_provenance_and_ethics.md     ← MyImm + ethics (BLOCKING decision)
│   ├── 09_submission_checklist.md
│   ├── 10_data_manifest.md
│   └── 11_figure_issue_matrix.md       ← 逐面板问题清单
├── manuscript/
│   ├── submitted/              ← exactly what was submitted (main.tex + figs + cls/bst)
│   └── revised/               ← working copy; colour reviewer-triggered edits here
├── code/
│   ├── (all project code)
│   └── revision/build_numbers.py   ← 生成唯一数字源
├── figure_rebuild/             ← 重画工作区 + original_code/（原绘图代码，不完整）
├── data/
│   ├── raw/                    ← original downloads (PEDS, VRC2, MyImm, IEDB, OSF)
│   ├── processed/              ← FASTAs, row→peptide maps
│   └── splits/                 ← frozen split locks
├── results/                    ← metrics, predictions, ablations, interpretability
└── scripts/                    ← fetch / verify / reproduce helpers
```

## Quick checks after cloning

```bash
python scripts/verify_checksums.py --manifest docs/checksums_repo.txt
bash   scripts/fetch_release_assets.sh          # downloads large assets from Releases
```

## Ground rules

- **Never** re-download PLM weights into this repo. They are available locally on the original machine only; the manifest lists what was used. If a re-run needs them, use HuggingFace IDs documented in `docs/10_data_manifest.md`.
- **Never** modify `manuscript/submitted/`. Work only in `manuscript/revised/`.
- Colour marking is **selective by design** (see `docs/03_color_coding_guide.md`). Silent fixes stay black.
- Every reported number must trace to a file in `results/` or to a script in `code/`. No hand-entered numbers.
