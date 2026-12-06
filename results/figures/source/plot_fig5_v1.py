# -*- coding: utf-8 -*-
"""Fig5 - External validation on MyImm (12,000 held-out infant-cohort peptides;
separate figure from VRC2 per rule 026). 3x3 grid, panel A spans 2x2."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from sklearn.metrics import matthews_corrcoef
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

set_style()
d = load_myimm()
b, y = d["b"], d["y"]

fig = plt.figure(figsize=(9.2, 10.4))
gs = fig.add_gridspec(3, 3, figure=fig, left=0.10, right=0.975, top=0.962, bottom=0.052,
                      wspace=0.44, hspace=0.50)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

# ---------- A (2x2): ROC ----------
ax = axat(0, 2, 0, 2)
ax.plot([0, 1], [0, 1], color=MIST, lw=0.7, ls="--", zorder=1)
series = [("OURS", d["ens"]), ("RF", d["rf"]), ("MHF", d["mhf"]), ("BP3", d["bp3"])]
for i, (k, p) in enumerate(series):
    roc(ax, b, p, MODEL_STYLE[k], auc_dy=0.062 * (len(series) - 1 - i))
ax.text(0.985, 0.02 + 0.062 * len(series), "AUROC", transform=ax.transAxes,
        ha="right", va="bottom", fontsize=5.8, color="#4A5B60")
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(-0.015, 1.015)
panel_letter(ax, "A")

# ---------- B: PR ----------
ax = axat(0, 1, 2, 3)
prev = b.mean()
for k, p in [("OURS", d["ens"]), ("RF", d["rf"]), ("MHF", d["mhf"]), ("BP3", d["bp3"])]:
    pr(ax, b, p, MODEL_STYLE[k])
ax.axhline(prev, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(0.03, prev + 0.025, "prevalence %.2f" % prev, fontsize=5.2, color="#5A6A70")
legend_out(ax)
ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(0, 1.04)
panel_letter(ax, "B")

# ---------- C: calibration ----------
ax = axat(1, 2, 2, 3)
calib(ax, b, d["ens"], MODEL_STYLE["OURS"])
calib(ax, b, d["rf"], MODEL_STYLE["RF"])
legend_out(ax)
ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed fraction")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
panel_letter(ax, "C")

# ---------- D: ranked lollipop (hero band, linear fit axis) ----------
ax = axat(2, 3, 0, 1)
rows = [("EpiPrev (ours)", roc_auc_score(b, d["ens"]), INK),
        ("RandomForest", roc_auc_score(b, d["rf"]), TERRA),
        ("HistGradBoost", roc_auc_score(b, d["hgb"]), SLATE),
        ("MHCFlurry", roc_auc_score(b, d["mhf"]), ORANGE),
        ("LogReg-L2", roc_auc_score(b, d["lgr"]), SLATE),
        ("BepiPred-3.0", roc_auc_score(b, d["bp3"]), GOLD)]
rows.sort(key=lambda r: r[1])
hero_band(ax, len(rows) - 1.45, len(rows) - 0.55, color=PALE_GOLD)
ax.axvspan(0.5, 0.9, color="none")
for i, (nm, v, c) in enumerate(rows):
    ax.plot([0.30, v], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
    ax.scatter([v], [i], s=26, color=c, zorder=5, ec="white", lw=0.5)
    ax.text(v + 0.015, i, "%.3f" % v, va="center", fontsize=5.2, color=c)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=5.6)
ax.set_xlim(0.30, 0.95)
ax.set_xlabel("AUROC")
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "D")

# ---------- E: raincloud ----------
ax = axat(2, 3, 1, 2)
NEUT = "#C7D2D5"
groups = [d["ens"][b == 1], d["ens"][b == 0], d["rf"][b == 1], d["rf"][b == 0]]
raincloud(ax, groups, [INK, NEUT, TERRA, "#EBD3CB"], [0.0, 0.62, 1.5, 2.12])
ax.set_xticks([0.31, 1.81]); ax.set_xticklabels(["EpiPrev", "RandomForest"], fontsize=6.0)
hd = [Patch(fc=INK, alpha=0.45, label="reactive"), Patch(fc=NEUT, alpha=0.7, label="non-reactive")]
ax.legend(handles=hd, loc="upper left", fontsize=5.2, bbox_to_anchor=(0, 1.04))
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_ylabel("Predicted score"); ax.set_xlim(-0.25, 2.7)
panel_letter(ax, "E")

# ---------- F: MCC threshold scan ----------
ax = axat(2, 3, 2, 3)
qs = np.linspace(0.05, 0.95, 19)
for k, p in [("OURS", d["ens"]), ("RF", d["rf"])]:
    mccs = [matthews_corrcoef(b, (p >= np.quantile(p, q)).astype(int)) for q in qs]
    ax.plot(qs * 100, mccs, **pkw(MODEL_STYLE[k]))
    i = int(np.argmax(mccs))
    ax.scatter([qs[i] * 100], [mccs[i]], s=30, fc="none", ec=GOLD, lw=1.2, zorder=6)
    ax.text(qs[i] * 100, mccs[i] + 0.02, "%.3f" % mccs[i], fontsize=5.0, ha="center",
            color=MODEL_STYLE[k]["color"])
ax.set_xlabel("Score threshold (percentile %)"); ax.set_ylabel("MCC")
ax.set_ylim(0, None)
panel_letter(ax, "F")

save_fig(fig, "Fig5_external_myimm")
print("Fig5 done")
