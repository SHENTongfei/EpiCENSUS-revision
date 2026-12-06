# -*- coding: utf-8 -*-
"""Fig3 v3 (5x5, spans 1-9 cells) - Internal benchmark, model = EpiCENSUS.
Layout: A ROC 3x3 | B PR,C calib,D EF stacked right | E rank-slope 1x3,
F ladder 1x2 | G rain,H bklollipop 1x2,I bootforest,J decile."""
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
rf_oof = np.load(R + "/preds/internal_rf_comp21_oof.npz")["oof_rf"]

fig = plt.figure(figsize=(13.6, 14.5))
gs = fig.add_gridspec(5, 5, figure=fig, left=0.058, right=0.988, top=0.978, bottom=0.034,
                      wspace=0.48, hspace=0.52)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

# ---------- A (3x3): ROC hero ----------
ax = axat(0, 3, 0, 3)
ax.plot([0, 1], [0, 1], color=MIST, lw=0.7, ls="--", zorder=1)
series = [("blend", d["blend"]), ("mlp", d["mlp"]), ("DolphynRF", d["drf"]),
          ("blm", d["blm"]), ("RFc", rf_oof), ("BP3", d["bp3"]), ("MHF", d["mhf"])]
SHORTA = {"blend": "EpiCENSUS", "mlp": "fused-MLP", "DolphynRF": "D-RF",
          "blm": "BLM-6T", "BP3": "BP3", "MHF": "MHF", "RFc": "RF"}
for i, (k, p) in enumerate(series):
    st = dict(MODEL_STYLE.get(k, MODEL_STYLE["RF"])); st["label"] = SHORTA[k]
    roc(ax, b, p, st, auc_dy=0.056 * (len(series) - 1 - i), auc_fs=6.2, auc_dx=-0.012)
ax.text(0.985, 0.02 + 0.056 * len(series), "AUROC", transform=ax.transAxes,
        ha="right", va="bottom", fontsize=8.6, color="#4A5B60")
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(-0.015, 1.015)
panel_letter(ax, "A", dx=-0.045)

# ---------- B: PR ----------
ax = axat(0, 1, 3, 5)
prev = b.mean()
for k, p in [("blend", d["blend"]), ("DolphynRF", d["drf"]), ("BP3", d["bp3"]), ("MHF", d["mhf"])]:
    pr(ax, b, p, MODEL_STYLE[k])
ax.axhline(prev, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(0.03, prev + 0.012, "prev. %.2f" % prev, fontsize=7.6, color="#5A6A70")
legend_out(ax)
ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(0, 1.04)
panel_letter(ax, "B", dx=-0.085)

# ---------- C: calibration ----------
ax = axat(1, 2, 3, 5)
calib(ax, b, d["blend"], MODEL_STYLE["blend"])
calib(ax, b, d["drf"], MODEL_STYLE["DolphynRF"])
legend_out(ax)
ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed fraction")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
panel_letter(ax, "C", dx=-0.085)

# ---------- D: EF@K ----------
ax = axat(2, 3, 3, 5)
ks = np.linspace(0.02, 0.30, 15)
for k, p in [("blend", d["blend"]), ("DolphynRF", d["drf"]), ("RFc", rf_oof), ("BP3", d["bp3"])]:
    kk, ef = ef_curve(b, y, p, ks)
    st = pkw(MODEL_STYLE.get(k, MODEL_STYLE["HGB"])); st["label"] = SHORTA.get(k, k)
    ax.plot(kk * 100, ef, **st)
ax.axhline(1, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(29.5, 1.06, "EF = 1", fontsize=7.6, color="#5A6A70", ha="right")
legend_out(ax)
ax.set_xlabel("Top-K screened (%)"); ax.set_ylabel("Enrichment factor")
panel_letter(ax, "D", dx=-0.085)

# ---------- F: composition ladder (1x2) ----------
ax = axat(3, 4, 0, 2)
steps = ["BLM-6T\n(+bio)", "+D580\n(fMLP)", "+3-way\n(FINAL)"]
sv = [roc_auc_score(b, d["blm"]), roc_auc_score(b, d["mlp"]), roc_auc_score(b, d["blend"])]
xs = [0, 1, 2]
ax.plot(xs, sv, color=INK, lw=2.4, zorder=4, solid_capstyle="round")
ax.fill_between(xs, min(sv) - 0.004, sv, color=PALE_INK, alpha=0.7, zorder=1)
for x, v in zip(xs, sv):
    ax.scatter([x], [v], s=70, color=INK, zorder=5, ec="white", lw=0.9)
    if x == 0:
        ax.text(x, v - 0.0026, "%.4f" % v, ha="center", va="top", fontsize=8.1, color=INK, fontweight="bold")
    else:
        ax.text(x, v + 0.0026, "%.4f" % v, ha="center", fontsize=8.1, color=INK, fontweight="bold")
chip(ax, 0.5, (sv[0] + sv[1]) / 2 + 0.0035, "+%.4f" % (sv[1] - sv[0]), color=TEAL)
chip(ax, 1.5, (sv[1] + sv[2]) / 2 + 0.0035, "+%.4f" % (sv[2] - sv[1]), color=TEAL)
ax.set_xticks(xs); ax.set_xticklabels(steps, fontsize=7.8)
ax.set_ylim(min(sv) - 0.007, max(sv) + 0.008)
ax.set_ylabel("AUROC (grouped OOF)")
panel_letter(ax, "F", dx=-0.115)

# ---------- E: rank-slope (1x3) ----------
ax = axat(3, 4, 2, 5)
mm_models = ["EpiCENSUS", "fMLP", "D-RF", "BLM", "RF", "HGB-e", "BP3", "MHF"]
mm_cols = [INK, INK, TERRA, SLATE, TERRA, SLATE, GOLD, ORANGE]
def mcc_at_best(p):
    ths = np.quantile(p, np.linspace(0.15, 0.85, 15))
    return max(matthews_corrcoef(b, (p >= t).astype(int)) for t in ths)
from scipy.stats import spearmanr as _sp
preds_l = [d["blend"], d["mlp"], d["drf"], d["blm"], rf_oof, d["hgb"], d["bp3"], d["mhf"]]
mvals = [[fn(p) for p in preds_l] for fn in (
    lambda p: roc_auc_score(b, p), mcc_at_best,
    lambda p: _sp(y, p)[0],
    lambda p: ef_curve(b, y, p, np.array([0.10]))[1][0])]
rank_slope(ax, mm_models, ["AUROC", "MCC", "rho", "EF@10"], mvals, colors=mm_cols, fs=5.6)
ax.set_xlim(-0.7, 7.7)
panel_letter(ax, "E", dx=-0.045)

# ---------- G: raincloud ----------
#G legend above
ax = axat(4, 5, 0, 1)
NEUT = "#C7D2D5"
groups = [d["blend"][b == 1], d["blend"][b == 0], d["drf"][b == 1], d["drf"][b == 0]]
raincloud(ax, groups, [INK, NEUT, TERRA, "#EBD3CB"], [0.0, 0.62, 1.5, 2.12])
ax.set_xticks([0.31, 1.81]); ax.set_xticklabels(["EpiCENSUS", "D-RF"], fontsize=8.1)
hd = [Patch(fc=INK, alpha=0.45, label="react."), Patch(fc=NEUT, alpha=0.7, label="non-react.")]
ax.legend(handles=hd, loc="lower left", fontsize=8.0, bbox_to_anchor=(0.055, 1.03), frameon=False)
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_ylabel("Score"); ax.set_xlim(-0.25, 2.7)
panel_letter(ax, "G", dx=-0.19)

# ---------- H: ranked lollipop broken (1x2) ----------
ax = axat(4, 5, 1, 3)
pub = jload(R + "/internal_grouped_fix.json")
rf_auc = pub["grouped_baselines"]["RF_comp21"]
models_e = [("EpiCENSUS", d["blend"], INK), ("fMLP", d["mlp"], INK),
            ("D-RF", d["drf"], TERRA), ("BLM-6T", d["blm"], SLATE),
            ("RF", None, TERRA), ("HGB-e", d["hgb"], SLATE),
            ("BP3", d["bp3"], GOLD), ("MHF", d["mhf"], ORANGE)]
vals = [roc_auc_score(b, p) if p is not None else rf_auc for _, p, _ in models_e]
order = np.argsort(vals)
names = [models_e[i][0] for i in order]; vv = [vals[i] for i in order]
cc = [models_e[i][2] for i in order]
hero_band(ax, len(vv) - 1.45, len(vv) - 0.55, color=PALE_GOLD)
DARK3 = {GOLD: "#7A6010", ORANGE: "#8F4A22"}
lo, hi = 0.44, 0.53; ulo, uhi = 0.70, 0.90
for i, (v, c) in enumerate(zip(vv, cc)):
    if v < 0.6:
        xx = np.interp((v - lo) / (hi - lo), [0, 1], [0.10, 0.40])
        ax.plot([0, xx * 1.35], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([xx * 1.35], [i], s=28, color=c, zorder=5, ec="white", lw=0.5)
        ax.text(xx * 1.35, i + 0.34, "%.3f" % v, va="center", ha="center", fontsize=6.8, color=c)
    else:
        xx = np.interp((v - ulo) / (uhi - ulo), [0, 1], [0.52, 1.0])
        ax.plot([0, xx * 1.35], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([xx * 1.35], [i], s=28, color=c, zorder=5, ec="white", lw=0.5)
        ax.text(xx * 1.35 + 0.04, i, "%.4f" % v if v == max(vals) else "%.3f" % v,
                va="center", fontsize=7.0, color=DARK3.get(c, c))
tick_lo = [0.46]; tick_hi = [0.72, 0.80, 0.88]
tpos = [np.interp((t - lo) / (hi - lo), [0, 1], [0.10, 0.40]) * 1.35 for t in tick_lo] + \
       [np.interp((t - ulo) / (uhi - ulo), [0, 1], [0.52, 1.0]) * 1.35 for t in tick_hi]
ax.set_xticks(tpos); ax.set_xticklabels(["%.2f" % t for t in tick_lo + tick_hi])
ax.set_xlim(-0.02, 1.62)
break_gutter(ax, 0.455, w=0.010)
ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=7.6)
ax.set_xlabel("AUROC (broken 0.53-0.70)", fontsize=8.6)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "H", dx=-0.075)

# ---------- I: bootstrap forest ----------
ax = axat(4, 5, 3, 4)
base_list = [("D-RF", d["drf"], TERRA), ("RF", rf_oof, TERRA), ("HGB-e", d["hgb"], SLATE),
             ("BP3", d["bp3"], GOLD), ("MHF", d["mhf"], ORANGE)]
names_k, pts, los, his, cols = [], [], [], [], []
for nm, p, c in base_list:
    pt, blo, bhi = boot_delta_auc(b, d["blend"], p, n_boot=200, seed=1)
    names_k.append(nm); pts.append(pt); los.append(blo); his.append(bhi); cols.append(c)
delta_forest(ax, names_k, pts, los, his, colors=cols, fs_lab=5.6, fs_val=5.0)
ax.set_xlabel("Bootstrap dAUROC (95% CI)", fontsize=8.6)
panel_letter(ax, "I", dx=-0.19)

# ---------- J: model x metric value-in-bubble ----------
ax = axat(4, 5, 4, 5)
mets_j = [("AUROC", lambda p: roc_auc_score(b, p), 0.42, 0.9),
          ("MCC", mcc_at_best, 0.05, 0.55),
          ("rho", lambda p: _sp(y, p)[0], 0.2, 0.6),
          ("EF10", lambda p: ef_curve(b, y, p, np.array([0.10]))[1][0], 1.0, 6.0)]
mcols_j = [("EpiCENSUS", d["blend"], INK), ("D-RF", d["drf"], TERRA),
           ("BP3", d["bp3"], GOLD), ("MHF", d["mhf"], ORANGE)]
for ci, (mn, fn, lo_, hi_) in enumerate(mets_j):
    for ri, (mn2, p, cc0) in enumerate(mcols_j):
        v = fn(p)
        t = np.clip((v - lo_) / (hi_ - lo_), 0, 1)
        s = 200 + t * 320
        ccol = CMAP_SEQ(0.15 + 0.8 * t)
        ax.scatter([ci], [ri], s=s, color=ccol, zorder=3, ec="white", lw=0.6)
        ax.text(ci, ri, "%.2f" % v, ha="center", va="center", fontsize=6.2,
                color=adapt_text(ccol), zorder=4)
ax.set_xticks(range(4)); ax.set_xticklabels([m[0] for m in mets_j], fontsize=7.6)
ax.set_yticks(range(4)); ax.set_yticklabels([m[0] for m in mcols_j], fontsize=7.6)
ax.set_xlim(-0.5, 3.5); ax.set_ylim(3.6, -0.6)
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
panel_letter(ax, "J", dx=-0.19)

save_fig(fig, "Fig3_internal_benchmark")
print("Fig3 v3 done")

# FONTS_SCALED_135
