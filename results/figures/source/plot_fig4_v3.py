# -*- coding: utf-8 -*-
"""Fig4 v3 (5x5) - External VRC2 validation, model = EpiCENSUS.
A ROC 3x3 | B PR, C calib, D genus bubble | E genus ROC, F ladder 1x2,
G bklollipop 1x2 | H bootforest 1x2, I hexbin 1x2, J dumbbell."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from matplotlib.lines import Line2D
from matplotlib.colors import PowerNorm

set_style()
d = load_vrc2()
b, y = d["b"], d["y"]

fig = plt.figure(figsize=(13.6, 14.5))
gs = fig.add_gridspec(5, 5, figure=fig, left=0.058, right=0.988, top=0.978, bottom=0.034,
                      wspace=0.50, hspace=0.54)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

# ---------- A (3x3): ROC hero ----------
ax = axat(0, 3, 0, 3)
ax.plot([0, 1], [0, 1], color=MIST, lw=0.7, ls="--", zorder=1)
series = [("OURS", d["ens"]), ("RF", d["rf"]), ("HGB", d["hgb"]), ("BP3", d["bp3"]), ("MHF", d["mhf"])]
for i, (k, p) in enumerate(series):
    roc(ax, b, p, MODEL_STYLE[k], auc_dy=0.052 * (len(series) - 1 - i), auc_fs=6.4)
ax.text(0.985, 0.02 + 0.052 * len(series), "AUROC", transform=ax.transAxes,
        ha="right", va="bottom", fontsize=8.6, color="#4A5B60")
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(-0.015, 1.015)
panel_letter(ax, "A", dx=-0.045)

# ---------- B: PR ----------
ax = axat(0, 1, 3, 5)
prev = b.mean()
for k, p in [("OURS", d["ens"]), ("RF", d["rf"]), ("BP3", d["bp3"]), ("MHF", d["mhf"])]:
    pr(ax, b, p, MODEL_STYLE[k])
ax.axhline(prev, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(0.03, prev + 0.02, "prev. %.2f" % prev, fontsize=7.6, color="#5A6A70")
legend_out(ax)
ax.set_xlabel("Recall"); ax.set_ylabel("Precision")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(0, 1.04)
panel_letter(ax, "B", dx=-0.085)

# ---------- C: calibration ----------
ax = axat(1, 2, 3, 5)
calib(ax, b, d["ens"], MODEL_STYLE["OURS"])
calib(ax, b, d["rf"], MODEL_STYLE["RF"])
legend_out(ax)
ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed fraction")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
panel_letter(ax, "C", dx=-0.085)

# ---------- D: genus x metric bubble ----------
ax = axat(2, 3, 3, 5)
fin = jload(R + "/final_vrc2.json")
genus_rows = [("CMV", "genus_Cytomegalovirus"), ("EBV", "genus_Lymphocryptovirus"),
              ("Ent", "genus_Enterovirus")]
mets_j = [("AUROC", "AUROC", 0.6, 1.0), ("MCC", "MCC", 0.3, 0.7),
          ("rho", "rho", 0.4, 0.8), ("EF10", "EF@10", 2.0, 6.0)]
for ri, (gl, gk) in enumerate(genus_rows):
    for ci, (mn, mk, lo_, hi_) in enumerate(mets_j):
        v = fin[gk][mk]
        t = np.clip((v - lo_) / (hi_ - lo_), 0, 1)
        s = 240 + t * 420
        ccol = CMAP_SEQ(0.15 + 0.8 * t)
        ax.scatter([ci], [ri], s=s, color=ccol, zorder=3, ec="white", lw=0.6)
        ax.text(ci, ri, "%.2f" % v, ha="center", va="center", fontsize=6.8,
                color=adapt_text(ccol), zorder=4)
ax.set_xticks(range(4)); ax.set_xticklabels([m[0] for m in mets_j], fontsize=8.1)
ax.set_yticks(range(3)); ax.set_yticklabels([g for g, _ in genus_rows], fontsize=8.6)
ax.set_xlim(-0.5, 3.5); ax.set_ylim(2.6, -0.6)
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
panel_letter(ax, "D", dx=-0.085)

# ---------- E: per-genus ROC ----------
ax = axat(3, 4, 0, 1)
ax.plot([0, 1], [0, 1], color=MIST, lw=0.7, ls="--", zorder=1)
for i, (gname, k) in enumerate([("Cytomegalovirus", "CMV"), ("Lymphocryptovirus", "EBV"),
                                ("Enterovirus", "Ent")]):
    m = d["genus"] == gname
    roc(ax, b[m], d["ens"][m], MODEL_STYLE[k], show_auc=False)
    a = roc_auc_score(b[m], d["ens"][m])
    ax.text(0.97, 0.05 + 0.10 * (2 - i), "%s %.3f" % (MODEL_STYLE[k]["label"], a),
            transform=ax.transAxes, ha="right", va="bottom", fontsize=7.3,
            color=MODEL_STYLE[k]["color"])
ax.text(0.97, 0.05 + 0.10 * 3, "All %.3f" % roc_auc_score(b, d["ens"]),
        transform=ax.transAxes, ha="right", va="bottom", fontsize=7.3, color="#8A9BA1")
ax.set_xlabel("FPR"); ax.set_ylabel("TPR")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(-0.015, 1.015)
panel_letter(ax, "E", dx=-0.19)

# ---------- F: protocol ladder (1x2) ----------
ax = axat(3, 4, 1, 3)
pc = jload(R + "/vrc2_protocol_check.json")
steps = [("0-shot", pc["zeroshot"]["AUROC"]), ("naive", pc["naive_pretrain"]["AUROC"]),
         ("scratch", pc["scratch"]["AUROC"]), ("P3", pc["p3"]["AUROC"])]
xs = range(len(steps))
ax.plot(xs, [s[1] for s in steps], color=INK, lw=2.4, zorder=4, solid_capstyle="round")
ax.fill_between(xs, min(s[1] for s in steps) - 0.01, [s[1] for s in steps], color=PALE_INK, alpha=0.7, zorder=1)
for xi, (nm, v) in zip(xs, steps):
    ax.scatter([xi], [v], s=66, color=INK, zorder=5, ec="white", lw=0.9)
    if xi == 0:
        ax.text(xi, v - 0.009, "%.4f" % v, ha="center", va="top", fontsize=7.8, color=INK, fontweight="bold")
    else:
        ax.text(xi, v + 0.006, "%.4f" % v, ha="center", fontsize=7.8, color=INK, fontweight="bold")
for xi in range(1, len(steps)):
    chip(ax, xi - 0.5, (steps[xi][1] + steps[xi-1][1]) / 2 + 0.012,
         "+%.3f" % (steps[xi][1] - steps[xi-1][1]), color=TEAL)
ax.set_xticks(list(xs)); ax.set_xticklabels([s[0] for s in steps], fontsize=8.1)
ax.set_ylim(0.68, 0.93); ax.set_ylabel("AUROC (80% held-out)")
panel_letter(ax, "F", dx=-0.115)

# ---------- G: ranked lollipop 11 models broken (1x2) ----------
ax = axat(3, 4, 3, 5)
bl = jload(R + "/baselines_vrc2.json")
rows = [("EpiCENSUS", roc_auc_score(b, d["ens"]), INK),
        ("RF", bl["classical_RandomForest"]["AUROC"], TERRA),
        ("SVM", bl["classical_SVM_RBF"]["AUROC"], SLATE),
        ("HGB", bl["classical_HistGradBoost"]["AUROC"], SLATE),
        ("MLP", bl["classical_MLP_sk"]["AUROC"], SLATE),
        ("LogReg", bl["classical_LogReg_L2"]["AUROC"], SLATE),
        ("kNN", bl["classical_KNN_k15"]["AUROC"], SLATE),
        ("Ridge", bl["classical_Ridge"]["AUROC"], SLATE),
        ("NB", bl["classical_GaussianNB"]["AUROC"], SLATE),
        ("BP3", bl["BP3_vrc2"]["AUROC"], GOLD),
        ("MHF", jload(R + "/baseline_mhcflurry_vrc2.json")["MHCFlurry_vrc2"]["AUROC"], ORANGE)]
rows.sort(key=lambda r: r[1])
hero_band(ax, len(rows) - 1.45, len(rows) - 0.55, color=PALE_GOLD)
lo, hi = 0.36, 0.50; ulo, uhi = 0.62, 0.92
for i, (nm, v, c) in enumerate(rows):
    if v < 0.55:
        xx = np.interp((v - lo) / (hi - lo), [0, 1], [0.06, 0.36])
        ax.plot([0, xx * 1.35], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([xx * 1.35], [i], s=26, color=c, zorder=5, ec="white", lw=0.5)
        ax.text(xx * 1.35, i + 0.36, "%.3f" % v, va="center", ha="center", fontsize=6.6, color=c)
    else:
        xx = np.interp((v - ulo) / (uhi - ulo), [0, 1], [0.48, 1.0])
        ax.plot([0, xx * 1.35], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([xx * 1.35], [i], s=26, color=c, zorder=5, ec="white", lw=0.5)
        ax.text(xx * 1.35 + 0.04, i, "%.3f" % v, va="center", fontsize=6.8, color=c)
tick_lo = [0.40, 0.48]; tick_hi = [0.72, 0.80, 0.88]
tpos = [np.interp((t - lo) / (hi - lo), [0, 1], [0.06, 0.36]) * 1.35 for t in tick_lo] + \
       [np.interp((t - ulo) / (uhi - ulo), [0, 1], [0.48, 1.0]) * 1.35 for t in tick_hi]
ax.set_xticks(tpos); ax.set_xticklabels(["%.2f" % t for t in tick_lo + tick_hi])
ax.set_xlim(-0.02, 1.40)
break_gutter(ax, 0.42, w=0.011)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=7.6)
ax.set_xlabel("AUROC (broken 0.50-0.62)", fontsize=8.6)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "G", dx=-0.075)

# ---------- H: bootstrap forest (1x2) ----------
ax = axat(4, 5, 0, 2)
base_list = [("RF", d["rf"], TERRA), ("HGB", d["hgb"], SLATE),
             ("BP3", d["bp3"], GOLD), ("MHF", d["mhf"], ORANGE)]
names_k, pts, los, his, cols = [], [], [], [], []
for nm, p, c in base_list:
    pt, blo, bhi = boot_delta_auc(b, d["ens"], p, n_boot=200, seed=2)
    names_k.append(nm); pts.append(pt); los.append(blo); his.append(bhi); cols.append(c)
delta_forest(ax, names_k, pts, los, his, colors=cols, fs_lab=6.0, fs_val=5.4)
ax.set_xlabel("Bootstrap dAUROC (ours - baseline), 95% CI", fontsize=8.6)
panel_letter(ax, "H", dx=-0.115)

# ---------- I: hexbin (1x2) ----------
ax = axat(4, 5, 2, 4)
hb = ax.hexbin(d["ens"], y, gridsize=38, cmap=CMAP_SEQ, mincnt=1, linewidths=0.1,
               norm=PowerNorm(0.35))
ax.plot([0, 1], [0, 1], color=TERRA, lw=0.9, ls="--", zorder=3)
rho = spearmanr(d["ens"], y)[0]
ax.text(0.04, 0.93, "rho = %.3f (n=%d)" % (rho, len(y)), transform=ax.transAxes,
        fontsize=7.8, va="top", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C9D4D7", lw=0.5))
cb = fig.colorbar(hb, ax=ax, pad=0.015, aspect=24)
cb.set_label("count", fontsize=7.3); cb.ax.tick_params(labelsize=7.0)
ax.set_xlabel("Predicted prevalence"); ax.set_ylabel("Observed prevalence")
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
panel_letter(ax, "I", dx=-0.075)

# ---------- J: full vs clean dumbbell ----------
ax = axat(4, 5, 4, 5)
full = fin["full"]; clean = fin["clean_no_overlap"]
mets = [("AUROC", full["AUROC"], clean["AUROC"]), ("MCC", full["MCC"], clean["MCC"]),
        ("rho", full["rho"], clean["rho"])]
for i, (nm, vf, vc) in enumerate(mets):
    ax.plot([vf, vc], [i, i], color=MIST, lw=1.6, zorder=2)
    ax.scatter([vf], [i], s=44, color=INK, zorder=5, ec="white", lw=0.6)
    ax.scatter([vc], [i - 0.17], s=44, color=TEAL, zorder=5, ec="white", lw=0.6)
    ax.text(max(vf, vc) + 0.03, i, "d=%.3f" % (vf - vc), va="center", fontsize=6.5, color="#5A6A70")
hd = [Line2D([], [], marker="o", ls="none", mfc=INK, mec="white", ms=5, label="full (n=5781)"),
      Line2D([], [], marker="o", ls="none", mfc=TEAL, mec="white", ms=5, label="clean (n=5742)")]
ax.legend(handles=hd, loc="lower left", bbox_to_anchor=(0.055, 1.02), fontsize=6.5, frameon=False)
ax.set_yticks(range(len(mets))); ax.set_yticklabels([m[0] for m in mets], fontsize=8.1)
ax.set_xlim(0.4, 1.02); ax.set_xlabel("Score (clean offset)", fontsize=8.4)
panel_letter(ax, "J", dx=-0.19)

save_fig(fig, "Fig4_external_vrc2")
print("Fig4 v3 done")

# FONTS_SCALED_135
