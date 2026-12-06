# -*- coding: utf-8 -*-
"""Fig5 v2 (4x4, near-square) - External validation on MyImm (separate figure
per rule 026). Panel A spans 2x2. New: bootstrap forest, ECDF, lift, hexbin,
decile capture, value-in-bubble metric matrix."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from sklearn.metrics import matthews_corrcoef
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.colors import PowerNorm

set_style()
d = load_myimm()
b, y = d["b"], d["y"]

fig = plt.figure(figsize=(11.6, 12.3))
gs = fig.add_gridspec(4, 4, figure=fig, left=0.062, right=0.985, top=0.972, bottom=0.042,
                      wspace=0.46, hspace=0.56)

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
ax = axat(0, 1, 3, 4)
calib(ax, b, d["ens"], MODEL_STYLE["OURS"])
calib(ax, b, d["rf"], MODEL_STYLE["RF"])
legend_out(ax)
ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed fraction")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
panel_letter(ax, "C")

# ---------- D: ranked lollipop ----------
ax = axat(1, 2, 2, 3)
rows = [("EpiPrev (ours)", roc_auc_score(b, d["ens"]), INK),
        ("RandomForest", roc_auc_score(b, d["rf"]), TERRA),
        ("HistGradBoost", roc_auc_score(b, d["hgb"]), SLATE),
        ("MHCFlurry", roc_auc_score(b, d["mhf"]), ORANGE),
        ("LogReg-L2", roc_auc_score(b, d["lgr"]), SLATE),
        ("BepiPred-3.0", roc_auc_score(b, d["bp3"]), GOLD)]
rows.sort(key=lambda r: r[1])
hero_band(ax, len(rows) - 1.45, len(rows) - 0.55, color=PALE_GOLD)
for i, (nm, v, c) in enumerate(rows):
    ax.plot([0.30, v], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
    ax.scatter([v], [i], s=26, color=c, zorder=5, ec="white", lw=0.5)
    ax.text(v + 0.015, i, "%.3f" % v, va="center", fontsize=5.2, color=c)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=5.6)
ax.set_xlim(0.30, 0.95); ax.set_xlabel("AUROC")
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "D")

# ---------- E: metric matrix value-in-bubble ----------
ax = axat(1, 2, 3, 4)
from scipy.stats import spearmanr as _sp
def mcc_at_best(p):
    ths = np.quantile(p, np.linspace(0.15, 0.85, 15))
    return max(matthews_corrcoef(b, (p >= t).astype(int)) for t in ths)
mnames = [("AUROC", lambda p: roc_auc_score(b, p), 0.3, 0.9),
          ("MCC", mcc_at_best, 0.1, 0.5),
          ("rho", lambda p: _sp(y, p)[0], 0.4, 0.8),
          ("EF@10", lambda p: ef_curve(b, y, p, np.array([0.10]))[1][0], 1.5, 4.0)]
model_cols = [("EpiPrev", d["ens"], INK), ("RF", d["rf"], TERRA), ("MHCFlurry", d["mhf"], ORANGE),
              ("BP3", d["bp3"], GOLD)]
for ci, (mn, fn, lo_, hi_) in enumerate(mnames):
    for ri, (mn2, p, cc) in enumerate(model_cols):
        v = fn(p)
        t = np.clip((v - lo_) / (hi_ - lo_), 0, 1)
        s = 260 + t * 380
        ccol = CMAP_SEQ(0.15 + 0.8 * t)
        ax.scatter([ci], [ri], s=s, color=ccol, zorder=3, ec="white", lw=0.6)
        ax.text(ci, ri, "%.2f" % v, ha="center", va="center", fontsize=4.9,
                color=adapt_text(ccol), zorder=4)
ax.set_xticks(range(4)); ax.set_xticklabels([m[0] for m in mnames], fontsize=5.8)
ax.set_yticks(range(4)); ax.set_yticklabels([m[0] for m in model_cols], fontsize=5.8)
ax.set_xlim(-0.5, 3.5); ax.set_ylim(3.6, -0.6)
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
ax.set_title("column-wise scaled", fontsize=4.8, color="#8A9BA1", loc="right", pad=1)
panel_letter(ax, "E")

# ---------- F: raincloud ----------
ax = axat(2, 3, 0, 1)
NEUT = "#C7D2D5"
groups = [d["ens"][b == 1], d["ens"][b == 0], d["rf"][b == 1], d["rf"][b == 0]]
raincloud(ax, groups, [INK, NEUT, TERRA, "#EBD3CB"], [0.0, 0.62, 1.5, 2.12])
ax.set_xticks([0.31, 1.81]); ax.set_xticklabels(["EpiPrev", "RandomForest"], fontsize=6.0)
hd = [Patch(fc=INK, alpha=0.45, label="reactive"), Patch(fc=NEUT, alpha=0.7, label="non-reactive")]
ax.legend(handles=hd, loc="upper left", fontsize=5.0, bbox_to_anchor=(0, 1.04))
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_ylabel("Predicted score"); ax.set_xlim(-0.25, 2.7)
panel_letter(ax, "F")

# ---------- G: MCC threshold scan ----------
ax = axat(2, 3, 1, 2)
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
panel_letter(ax, "G")

# ---------- H: hexbin obs vs pred ----------
ax = axat(2, 3, 2, 3)
hb = ax.hexbin(d["ens"], y, gridsize=32, cmap=CMAP_SEQ, mincnt=1, linewidths=0.1,
               norm=PowerNorm(0.35))
ax.plot([0, 1], [0, 1], color=TERRA, lw=0.9, ls="--", zorder=3)
rho = spearmanr(d["ens"], y)[0]
ax.text(0.04, 0.93, "rho = %.3f\nn = %d" % (rho, len(y)), transform=ax.transAxes,
        fontsize=5.4, va="top", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C9D4D7", lw=0.5))
cb = fig.colorbar(hb, ax=ax, pad=0.02, aspect=22)
cb.set_label("peptides", fontsize=5.2); cb.ax.tick_params(labelsize=5.0)
ax.set_xlabel("Predicted prevalence"); ax.set_ylabel("Observed prevalence")
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
panel_letter(ax, "H")

# ---------- I: decile capture ----------
ax = axat(2, 3, 3, 4)
xs_, ys_, lo_, hi_ = decile_capture(y, d["ens"])
ax.bar(xs_, ys_, width=0.72, color=PALE_INK, edgecolor=INK, lw=0.7, zorder=2)
ax.errorbar(xs_, ys_, yerr=[ys_ - lo_, hi_ - ys_], fmt="none", ecolor=INK,
            elinewidth=0.7, capsize=1.4, zorder=4)
ax.axhline(y.mean(), color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(0.3, y.mean() + 0.03, "prior %.2f" % y.mean(), fontsize=5.0, color="#5A6A70", ha="left")
ax.set_xticks(range(1, 11)); ax.set_xlabel("Predicted-score decile")
ax.set_ylabel("Observed prevalence"); ax.set_xlim(0, 10.6); ax.set_ylim(0, 1.0)
panel_letter(ax, "I")

# ---------- J: bootstrap dAUC forest ----------
ax = axat(3, 4, 0, 1)
base_list = [("RandomForest", d["rf"]), ("HistGradBoost", d["hgb"]),
             ("MHCFlurry", d["mhf"]), ("BepiPred-3.0", d["bp3"])]
names_k, pts, los, his, cols = [], [], [], [], []
for nm, p in base_list:
    pt, blo, bhi = boot_delta_auc(b, d["ens"], p, n_boot=200, seed=3)
    names_k.append(nm); pts.append(pt); los.append(blo); his.append(bhi)
    cols.append(TERRA if nm == "RandomForest" else (SLATE if nm == "HistGradBoost"
                else (ORANGE if nm == "MHCFlurry" else GOLD)))
delta_forest(ax, names_k, pts, los, his, colors=cols, fs_lab=5.4, fs_val=5.0)
ax.set_xlabel("Bootstrap dAUROC (ours - baseline), 95% CI", fontsize=6.2)
panel_letter(ax, "J")

# ---------- K: ECDF by class ----------
ax = axat(3, 4, 1, 2)
ecdf_plot(ax, [(d["ens"][b == 1], dict(color=INK, lw=1.5, ls="-", zorder=5, label="reactive")),
               (d["ens"][b == 0], dict(color=INK, lw=1.1, ls="--", zorder=4, label="non-reactive")),
               (d["rf"][b == 1], dict(color=TERRA, lw=1.3, ls="-", zorder=4, label="reactive (RF)")),
               (d["rf"][b == 0], dict(color=TERRA, lw=1.0, ls="--", zorder=3, label="non-react. (RF)"))], None)
legend_out(ax, y=0.99)
ax.set_xlabel("Predicted score"); ax.set_ylabel("ECDF")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(0, 1.02)
panel_letter(ax, "K")

# ---------- L: cumulative gain ----------
ax = axat(3, 4, 2, 3)
ks_m = np.linspace(0.01, 0.30, 30)
def lift_curve100(ax, b, y, p, style, ks):
    th_y = np.quantile(y, 0.90); ytop = (y >= th_y).astype(int)
    order = np.argsort(-p)
    cum = np.cumsum(ytop[order]) / max(ytop.sum(), 1) * 100.0
    n = len(y)
    ax.plot(ks * 100, np.interp(ks * n, np.arange(1, n + 1), cum), **pkw(style))
for k, p in [("OURS", d["ens"]), ("RF", d["rf"])]:
    lift_curve100(ax, b, y, p, MODEL_STYLE[k], ks_m)
ax.plot([1, 30], [1, 30], color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(29, 27.5, "random", fontsize=5.0, color="#8A9BA1", ha="right")
legend_out(ax)
ax.set_xlabel("Top-K screened (%)"); ax.set_ylabel("Cumulative gain (% of actives)")
ax.set_xlim(1, 30); ax.set_ylim(1, 100)
panel_letter(ax, "L")

# ---------- M: EF@K ----------
ax = axat(3, 4, 3, 4)
ks = np.linspace(0.02, 0.30, 15)
for k, p in [("OURS", d["ens"]), ("RF", d["rf"]), ("BP3", d["bp3"])]:
    kk, ef = ef_curve(b, y, p, ks)
    st = pkw(MODEL_STYLE[k]); st["label"] = MODEL_STYLE[k]["label"]
    ax.plot(kk * 100, ef, **st)
ax.axhline(1, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(29.5, 1.12, "EF = 1", fontsize=5.2, color="#5A6A70", ha="right")
legend_out(ax)
ax.set_xlabel("Top-K screened (%)"); ax.set_ylabel("Enrichment factor")
panel_letter(ax, "M")

save_fig(fig, "Fig5_external_myimm")
print("Fig5 v2 done")
