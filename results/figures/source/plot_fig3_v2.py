# -*- coding: utf-8 -*-
"""Fig3 v2 (4x4, near-square) - Internal benchmark on PEDS (46,070 rows,
segment-GroupKFold honest). Panel A spans 2x2. New panels: ECDF by class,
bootstrap dAUC forest, rank-slope across 4 metrics."""
import os, sys, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from sklearn.metrics import matthews_corrcoef
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

set_style()
d = load_internal()
b, y = d["b"], d["y"]

fig = plt.figure(figsize=(11.6, 12.3))
gs = fig.add_gridspec(4, 4, figure=fig, left=0.062, right=0.985, top=0.972, bottom=0.042,
                      wspace=0.46, hspace=0.54)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

SHORT = {"blend": "EpiPrev hybrid", "mlp": "fused-MLP", "DolphynRF": "Dolphyn-RF",
         "blm": "BLM concat", "HGB": "HistGradBoost", "BP3": "BP3", "MHF": "MHCFlurry"}

# ---------- A (2x2): ROC ----------
ax = axat(0, 2, 0, 2)
ax.plot([0, 1], [0, 1], color=MIST, lw=0.7, ls="--", zorder=1)
series = [("blend", d["blend"]), ("mlp", d["mlp"]), ("DolphynRF", d["drf"]),
          ("blm", d["blm"]), ("HGB", d["hgb"]), ("BP3", d["bp3"]), ("MHF", d["mhf"])]
for i, (k, p) in enumerate(series):
    st = dict(MODEL_STYLE[k]); st["label"] = SHORT[k]
    roc(ax, b, p, st, auc_dy=0.040 * (len(series) - 1 - i))
ax.text(0.985, 0.02 + 0.040 * len(series), "AUROC", transform=ax.transAxes,
        ha="right", va="bottom", fontsize=5.8, color="#4A5B60")
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(-0.015, 1.015)
panel_letter(ax, "A")

# ---------- B: PR ----------
ax = axat(0, 1, 2, 3)
prev = b.mean()
for k, p in [("blend", d["blend"]), ("DolphynRF", d["drf"]), ("BP3", d["bp3"]), ("MHF", d["mhf"])]:
    pr(ax, b, p, MODEL_STYLE[k])
ax.axhline(prev, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(0.03, prev + 0.012, "prevalence %.2f" % prev, fontsize=5.2, color="#5A6A70")
legend_out(ax)
ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(0, 1.04)
panel_letter(ax, "B")

# ---------- C: calibration ----------
ax = axat(0, 1, 3, 4)
calib(ax, b, d["blend"], MODEL_STYLE["blend"])
calib(ax, b, d["drf"], MODEL_STYLE["DolphynRF"])
legend_out(ax)
ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed fraction")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
panel_letter(ax, "C")

# ---------- D: EF@K ----------
ax = axat(1, 2, 2, 3)
ks = np.linspace(0.02, 0.30, 15)
for k, p in [("blend", d["blend"]), ("DolphynRF", d["drf"]), ("HGB", d["hgb"]), ("BP3", d["bp3"])]:
    kk, ef = ef_curve(b, y, p, ks)
    st = pkw(MODEL_STYLE[k]); st["label"] = SHORT.get(k, MODEL_STYLE[k]["label"])
    ax.plot(kk * 100, ef, **st)
ax.axhline(1, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(29.5, 1.06, "EF = 1", fontsize=5.2, color="#5A6A70", ha="right")
legend_out(ax)
ax.set_xlabel("Top-K screened (%)"); ax.set_ylabel("Enrichment factor")
panel_letter(ax, "D")

# ---------- E: ranked lollipop (broken axis) ----------
ax = axat(1, 2, 3, 4)
pub = jload(R + "/internal_grouped_fix.json")
rf_auc = pub["grouped_baselines"]["RF_comp21"]
models_e = [("EpiPrev hybrid", d["blend"], INK), ("fused-MLP", d["mlp"], INK),
            ("Dolphyn-RF", d["drf"], TERRA), ("BLM concat", d["blm"], SLATE),
            ("RandomForest", None, TERRA), ("HistGradBoost", d["hgb"], SLATE),
            ("BepiPred-3.0", d["bp3"], GOLD), ("MHCFlurry", d["mhf"], ORANGE)]
vals = [roc_auc_score(b, p) if p is not None else rf_auc for _, p, _ in models_e]
order = np.argsort(vals)
names = [models_e[i][0] for i in order]; vv = [vals[i] for i in order]
cc = [models_e[i][2] for i in order]
hero_band(ax, len(vv) - 1.45, len(vv) - 0.55, color=PALE_GOLD)
lo, hi = 0.44, 0.53; ulo, uhi = 0.70, 0.90
for i, (v, c) in enumerate(zip(vv, cc)):
    if v < 0.6:
        xx = np.interp((v - lo) / (hi - lo), [0, 1], [0.10, 0.40])
        ax.plot([0, xx * 1.35], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([xx * 1.35], [i], s=26, color=c, zorder=5, ec="white", lw=0.5)
        ax.text(xx * 1.35, i + 0.34, "%.3f" % v, va="center", ha="center", fontsize=4.9, color=c)
    else:
        xx = np.interp((v - ulo) / (uhi - ulo), [0, 1], [0.52, 1.0])
        ax.plot([0, xx * 1.35], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([xx * 1.35], [i], s=26, color=c, zorder=5, ec="white", lw=0.5)
        ax.text(xx * 1.35 + 0.04, i, "%.4f" % v if v == max(vals) else "%.3f" % v,
                va="center", fontsize=5.2, color=c)
tick_lo = [0.46]; tick_hi = [0.72, 0.80, 0.88]
tpos = [np.interp((t - lo) / (hi - lo), [0, 1], [0.10, 0.40]) * 1.35 for t in tick_lo] + \
       [np.interp((t - ulo) / (uhi - ulo), [0, 1], [0.52, 1.0]) * 1.35 for t in tick_hi]
ax.set_xticks(tpos); ax.set_xticklabels(["%.2f" % t for t in tick_lo + tick_hi])
ax.set_xlim(-0.02, 1.62)
break_gutter(ax, 0.455, w=0.010)
ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=5.4)
ax.set_xlabel("AUROC (axis broken 0.53-0.70)", fontsize=6.2)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "E")

# ---------- F: composition ladder ----------
ax = axat(2, 3, 0, 1)
steps = ["BLM concat\n(+inv. bio)", "+ Dolphyn 580\n(fused-MLP)", "+ 3-way hybrid\n(FINAL)"]
sv = [roc_auc_score(b, d["blm"]), roc_auc_score(b, d["mlp"]), roc_auc_score(b, d["blend"])]
xs = [0, 1, 2]
ax.plot(xs, sv, color=INK, lw=2.2, zorder=4, solid_capstyle="round")
ax.fill_between(xs, min(sv) - 0.004, sv, color=PALE_INK, alpha=0.7, zorder=1)
for x, v in zip(xs, sv):
    ax.scatter([x], [v], s=64, color=INK, zorder=5, ec="white", lw=0.9)
    if x == 0:
        ax.text(x, v - 0.0025, "%.4f" % v, ha="center", va="top", fontsize=5.6, color=INK, fontweight="bold")
    else:
        ax.text(x, v + 0.0025, "%.4f" % v, ha="center", fontsize=5.6, color=INK, fontweight="bold")
chip(ax, 0.5, (sv[0] + sv[1]) / 2 + 0.0035, "+%.4f" % (sv[1] - sv[0]), color=TEAL)
chip(ax, 1.5, (sv[1] + sv[2]) / 2 + 0.0035, "+%.4f" % (sv[2] - sv[1]), color=TEAL)
ax.set_xticks(xs); ax.set_xticklabels(steps, fontsize=5.2)
ax.set_ylim(min(sv) - 0.006, max(sv) + 0.008)
ax.set_ylabel("AUROC (grouped OOF)")
panel_letter(ax, "F")

# ---------- G: raincloud ----------
ax = axat(2, 3, 1, 2)
NEUT = "#C7D2D5"
groups = [d["blend"][b == 1], d["blend"][b == 0], d["drf"][b == 1], d["drf"][b == 0]]
raincloud(ax, groups, [INK, NEUT, TERRA, "#EBD3CB"], [0.0, 0.62, 1.5, 2.12])
ax.set_xticks([0.31, 1.81]); ax.set_xticklabels(["EpiPrev", "Dolphyn-RF"], fontsize=6.0)
hd = [Patch(fc=INK, alpha=0.45, label="reactive"), Patch(fc=NEUT, alpha=0.7, label="non-reactive")]
ax.legend(handles=hd, loc="upper left", fontsize=5.0, bbox_to_anchor=(0, 1.04))
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_ylabel("Predicted score"); ax.set_xlim(-0.25, 2.7)
panel_letter(ax, "G")

# ---------- H: MCC threshold scan ----------
ax = axat(2, 3, 2, 3)
qs = np.linspace(0.05, 0.95, 19)
for k, p in [("blend", d["blend"]), ("DolphynRF", d["drf"]), ("HGB", d["hgb"])]:
    mccs = [matthews_corrcoef(b, (p >= np.quantile(p, q)).astype(int)) for q in qs]
    st = pkw(MODEL_STYLE[k]); st["label"] = SHORT.get(k, MODEL_STYLE[k]["label"])
    ax.plot(qs * 100, mccs, **st)
    i = int(np.argmax(mccs))
    ax.scatter([qs[i] * 100], [mccs[i]], s=30, fc="none", ec=GOLD, lw=1.2, zorder=6)
    ax.text(qs[i] * 100, mccs[i] + 0.02, "%.3f" % mccs[i], fontsize=5.0, ha="center",
            color=MODEL_STYLE[k]["color"])
ax.set_xlabel("Score threshold (percentile %)")
ax.set_ylabel("MCC")
ax.set_ylim(0, None)
panel_letter(ax, "H")

# ---------- I: decile capture ----------
ax = axat(2, 3, 3, 4)
xs_, ys_, lo_, hi_ = decile_capture(y, d["blend"])
ax.bar(xs_, ys_, width=0.72, color=PALE_INK, edgecolor=INK, lw=0.7, zorder=2)
ax.errorbar(xs_, ys_, yerr=[ys_ - lo_, hi_ - ys_], fmt="none", ecolor=INK,
            elinewidth=0.7, capsize=1.4, zorder=4)
xs2, ys2, _, _ = decile_capture(y, d["drf"])
ax.scatter(xs2, ys2, s=11, fc="white", ec=TERRA, lw=0.9, zorder=5)
ax.axhline(y.mean(), color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(9.6, y.mean() + 0.015, "prior %.2f" % y.mean(), fontsize=5.0, color="#5A6A70", ha="right")
hd = [Patch(fc=PALE_INK, ec=INK, lw=0.7, label="EpiPrev (95% CI)"),
      Line2D([], [], marker="o", ls="none", mfc="white", mec=TERRA, mew=0.9, ms=4, label="Dolphyn-RF")]
ax.legend(handles=hd, loc="upper left", fontsize=5.0, bbox_to_anchor=(0, 1.04))
ax.set_xticks(range(1, 11))
ax.set_xlabel("Predicted-score decile")
ax.set_ylabel("Observed prevalence"); ax.set_xlim(0, 10.6); ax.set_ylim(0, 0.62)
panel_letter(ax, "I")

# ---------- J: ECDF by class ----------
ax = axat(3, 4, 0, 1)
ecdf_plot(ax, [(d["blend"][b == 1], dict(color=INK, lw=1.5, ls="-", zorder=5, label="reactive")),
               (d["blend"][b == 0], dict(color=INK, lw=1.1, ls="--", zorder=4, label="non-reactive")),
               (d["drf"][b == 1], dict(color=TERRA, lw=1.3, ls="-", zorder=4, label="reactive (DRF)")),
               (d["drf"][b == 0], dict(color=TERRA, lw=1.0, ls="--", zorder=3, label="non-react. (DRF)"))], None)
ks_ax = np.linspace(0.02, 0.30, 15)
legend_out(ax)
ax.set_xlabel("Predicted score"); ax.set_ylabel("ECDF")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(0, 1.02)
panel_letter(ax, "J")

def load_rf():
    return np.load(R + "/preds/internal_rf_comp21_oof.npz")["oof_rf"]

# ---------- K: bootstrap dAUC forest ----------
ax = axat(3, 4, 1, 2)
base_list = [("Dolphyn-RF", d["drf"]), ("RandomForest", load_rf()), ("HistGradBoost", d["hgb"]),
             ("BepiPred-3.0", d["bp3"]), ("MHCFlurry", d["mhf"])]
names_k, pts, los, his, cols = [], [], [], [], []
for nm, p in base_list:
    pt, blo, bhi = boot_delta_auc(b, d["blend"], p, n_boot=200, seed=1)
    names_k.append(nm); pts.append(pt); los.append(blo); his.append(bhi)
    cols.append(TERRA if nm == "Dolphyn-RF" else (GOLD if nm == "BepiPred-3.0" else (ORANGE if nm == "MHCFlurry" else SLATE)))
delta_forest(ax, names_k, pts, los, his, colors=cols, fs_lab=5.6, fs_val=5.0)
ax.set_xlabel("Bootstrap dAUROC (ours - baseline), 95% CI", fontsize=6.2)
panel_letter(ax, "K")

# ---------- L: rank-slope across metrics (1x2 span) ----------
ax = axat(3, 4, 2, 4)
mm_models = ["EpiPrev", "fused-MLP", "Dolphyn-RF", "BLM", "RF", "HGB", "BP3", "MHCFlurry"]
mm_cols = [INK, INK, TERRA, SLATE, TERRA, SLATE, GOLD, ORANGE]
def mcc_at_best(p):
    ths = np.quantile(p, np.linspace(0.15, 0.85, 15))
    return max(matthews_corrcoef(b, (p >= t).astype(int)) for t in ths)
from scipy.stats import spearmanr as _sp
rf_oof = load_rf()
mvals = []
for mi, fn in enumerate([
        lambda p: roc_auc_score(b, p),
        mcc_at_best,
        lambda p: _sp(y, p)[0],
        lambda p: ef_curve(b, y, p, np.array([0.10]))[1][0]]):
    row = []
    for nm, p in zip(mm_models, [d["blend"], d["mlp"], d["drf"], d["blm"], rf_oof, d["hgb"], d["bp3"], d["mhf"]]):
        row.append(fn(p))
    mvals.append(row)
rank_slope(ax, mm_models, ["AUROC", "MCC", "Spearman rho", "EF@10"], mvals,
           colors=mm_cols, fs=4.4)
ax.set_xlim(-0.7, 7.7)
panel_letter(ax, "L")

save_fig(fig, "Fig3_internal_benchmark")
print("Fig3 v2 done")
