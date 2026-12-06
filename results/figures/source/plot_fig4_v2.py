# -*- coding: utf-8 -*-
"""Fig4 v2 (4x4, near-square) - External validation on corrected VRC2.
Panel A spans 2x2. New: genus x metric value-in-bubble, bootstrap dAUC forest,
ECDF by class, cumulative-gain lift curves."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.colors import PowerNorm

set_style()
d = load_vrc2()
b, y = d["b"], d["y"]

fig = plt.figure(figsize=(11.6, 12.3))
gs = fig.add_gridspec(4, 4, figure=fig, left=0.062, right=0.985, top=0.972, bottom=0.042,
                      wspace=0.46, hspace=0.56)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

# ---------- A (2x2): ROC ----------
ax = axat(0, 2, 0, 2)
ax.plot([0, 1], [0, 1], color=MIST, lw=0.7, ls="--", zorder=1)
series = [("OURS", d["ens"]), ("RF", d["rf"]), ("HGB", d["hgb"]), ("BP3", d["bp3"]), ("MHF", d["mhf"])]
for i, (k, p) in enumerate(series):
    roc(ax, b, p, MODEL_STYLE[k], auc_dy=0.055 * (len(series) - 1 - i))
ax.text(0.985, 0.02 + 0.055 * len(series), "AUROC", transform=ax.transAxes,
        ha="right", va="bottom", fontsize=5.8, color="#4A5B60")
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(-0.015, 1.015)
panel_letter(ax, "A")

# ---------- B: PR ----------
ax = axat(0, 1, 2, 3)
prev = b.mean()
for k, p in [("OURS", d["ens"]), ("RF", d["rf"]), ("BP3", d["bp3"]), ("MHF", d["mhf"])]:
    pr(ax, b, p, MODEL_STYLE[k])
ax.axhline(prev, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(0.03, prev + 0.02, "prevalence %.2f" % prev, fontsize=5.2, color="#5A6A70")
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

# ---------- D: per-genus ROC ----------
ax = axat(1, 2, 2, 3)
ax.plot([0, 1], [0, 1], color=MIST, lw=0.7, ls="--", zorder=1)
fpr, tpr, _ = roc_curve(b, d["ens"])
ax.plot(fpr, tpr, **pkw(MODEL_STYLE["FULL"]))
for i, (gname, k) in enumerate([("Cytomegalovirus", "CMV"), ("Lymphocryptovirus", "EBV"),
                                ("Enterovirus", "Entero")]):
    m = d["genus"] == gname
    roc(ax, b[m], d["ens"][m], MODEL_STYLE[k], show_auc=False)
    a = roc_auc_score(b[m], d["ens"][m])
    ax.text(0.985, 0.05 + 0.09 * (2 - i), "%s %.3f (n=%d)" % (MODEL_STYLE[k]["label"], a, m.sum()),
            transform=ax.transAxes, ha="right", va="bottom", fontsize=5.4, color=MODEL_STYLE[k]["color"])
ax.text(0.985, 0.05 + 0.09 * 3, "All %.3f" % roc_auc_score(b, d["ens"]),
        transform=ax.transAxes, ha="right", va="bottom", fontsize=5.4, color="#8A9BA1")
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate")
ax.set_xlim(-0.015, 1.015); ax.set_ylim(-0.015, 1.015)
panel_letter(ax, "D")

# ---------- E: full vs clean dumbbell ----------
ax = axat(1, 2, 3, 4)
fin = jload(R + "/final_vrc2.json")
full = fin["full"]; clean = fin["clean_no_overlap"]
mets = [("AUROC", full["AUROC"], clean["AUROC"]), ("MCC", full["MCC"], clean["MCC"]),
        ("Spearman rho", full["rho"], clean["rho"])]
for i, (nm, vf, vc) in enumerate(mets):
    ax.plot([vf, vc], [i, i], color=MIST, lw=1.6, zorder=2)
    ax.scatter([vf], [i], s=42, color=INK, zorder=5, ec="white", lw=0.6)
    ax.scatter([vc], [i - 0.16], s=42, color=TEAL, zorder=5, ec="white", lw=0.6)
    ax.text(max(vf, vc) + 0.04, i, "d=%.3f" % (vf - vc), va="center", fontsize=5.0, color="#5A6A70")
hd = [Line2D([], [], marker="o", ls="none", mfc=INK, mec="white", ms=5, label="full (n=5781)"),
      Line2D([], [], marker="o", ls="none", mfc=TEAL, mec="white", ms=5, label="clean (n=5742)")]
ax.legend(handles=hd, loc="upper left", fontsize=5.0, bbox_to_anchor=(0, 1.06))
ax.set_yticks(range(len(mets))); ax.set_yticklabels([m[0] for m in mets], fontsize=5.8)
ax.set_xlim(0.4, 1.02); ax.set_xlabel("Score (clean dots offset)")
panel_letter(ax, "E")

# ---------- F: protocol ladder ----------
ax = axat(2, 3, 0, 1)
pc = jload(R + "/vrc2_protocol_check.json")
steps = [("zero-shot", pc["zeroshot"]["AUROC"]), ("naive pretrain", pc["naive_pretrain"]["AUROC"]),
         ("scratch", pc["scratch"]["AUROC"]), ("P3 (SP + calib)", pc["p3"]["AUROC"])]
xs = range(len(steps))
ax.plot(xs, [s[1] for s in steps], color=INK, lw=2.2, zorder=4, solid_capstyle="round")
ax.fill_between(xs, min(s[1] for s in steps) - 0.01, [s[1] for s in steps], color=PALE_INK, alpha=0.7, zorder=1)
for xi, (nm, v) in zip(xs, steps):
    if xi == 0:
        ax.text(xi, v - 0.008, "%.4f" % v, ha="center", va="top", fontsize=5.6, color=INK, fontweight="bold")
    else:
        ax.text(xi, v + 0.006, "%.4f" % v, ha="center", fontsize=5.6, color=INK, fontweight="bold")
    ax.scatter([xi], [v], s=62, color=INK, zorder=5, ec="white", lw=0.9)
for x in range(1, len(steps)):
    chip(ax, x - 0.5, (steps[x][1] + steps[x-1][1]) / 2 + 0.012,
         "+%.3f" % (steps[x][1] - steps[x-1][1]), color=TEAL)
ax.set_xticks(list(xs)); ax.set_xticklabels([s[0] for s in steps], fontsize=5.0)
ax.set_ylim(0.68, 0.93); ax.set_ylabel("AUROC (80% held-out)")
panel_letter(ax, "F")

# ---------- G: EF@K ----------
ax = axat(2, 3, 1, 2)
ks = np.linspace(0.02, 0.30, 15)
for k, p in [("OURS", d["ens"]), ("RF", d["rf"]), ("BP3", d["bp3"])]:
    kk, ef = ef_curve(b, y, p, ks)
    st = pkw(MODEL_STYLE[k]); st["label"] = MODEL_STYLE[k]["label"]
    ax.plot(kk * 100, ef, **st)
ax.axhline(1, color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(29.5, 1.12, "EF = 1", fontsize=5.2, color="#5A6A70", ha="right")
legend_out(ax)
ax.set_xlabel("Top-K screened (%)"); ax.set_ylabel("Enrichment factor")
panel_letter(ax, "G")

# ---------- H: ranked lollipop all models (broken axis) ----------
ax = axat(2, 3, 2, 3)
bl = jload(R + "/baselines_vrc2.json")
rows = [("EpiPrev (ours)", roc_auc_score(b, d["ens"]), INK),
        ("RandomForest", bl["classical_RandomForest"]["AUROC"], TERRA),
        ("SVM-RBF", bl["classical_SVM_RBF"]["AUROC"], SLATE),
        ("HistGradBoost", bl["classical_HistGradBoost"]["AUROC"], SLATE),
        ("MLP (sk)", bl["classical_MLP_sk"]["AUROC"], SLATE),
        ("LogReg-L2", bl["classical_LogReg_L2"]["AUROC"], SLATE),
        ("KNN k15", bl["classical_KNN_k15"]["AUROC"], SLATE),
        ("Ridge", bl["classical_Ridge"]["AUROC"], SLATE),
        ("GaussianNB", bl["classical_GaussianNB"]["AUROC"], SLATE),
        ("BepiPred-3.0", bl["BP3_vrc2"]["AUROC"], GOLD),
        ("MHCFlurry", jload(R + "/baseline_mhcflurry_vrc2.json")["MHCFlurry_vrc2"]["AUROC"], ORANGE)]
rows.sort(key=lambda r: r[1])
hero_band(ax, len(rows) - 1.45, len(rows) - 0.55, color=PALE_GOLD)
lo, hi = 0.36, 0.50; ulo, uhi = 0.62, 0.92
for i, (nm, v, c) in enumerate(rows):
    if v < 0.55:
        xx = np.interp((v - lo) / (hi - lo), [0, 1], [0.06, 0.36])
        ax.plot([0, xx * 1.35], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([xx * 1.35], [i], s=24, color=c, zorder=5, ec="white", lw=0.5)
        ax.text(xx * 1.35, i + 0.36, "%.3f" % v, va="center", ha="center", fontsize=4.9, color=c)
    else:
        xx = np.interp((v - ulo) / (uhi - ulo), [0, 1], [0.48, 1.0])
        ax.plot([0, xx * 1.35], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([xx * 1.35], [i], s=24, color=c, zorder=5, ec="white", lw=0.5)
        ax.text(xx * 1.35 + 0.04, i, "%.3f" % v, va="center", fontsize=5.0, color=c)
tick_lo = [0.40, 0.48]; tick_hi = [0.72, 0.80, 0.88]
tpos = [np.interp((t - lo) / (hi - lo), [0, 1], [0.06, 0.36]) * 1.35 for t in tick_lo] + \
       [np.interp((t - ulo) / (uhi - ulo), [0, 1], [0.48, 1.0]) * 1.35 for t in tick_hi]
ax.set_xticks(tpos); ax.set_xticklabels(["%.2f" % t for t in tick_lo + tick_hi])
ax.set_xlim(-0.02, 1.40)
break_gutter(ax, 0.42, w=0.011)
ax.set_yticks(range(len(rows))); ax.set_yticklabels([r[0] for r in rows], fontsize=5.2)
ax.set_xlabel("AUROC (axis broken 0.50-0.62)", fontsize=6.2)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "H")

# ---------- I: observed vs predicted hexbin ----------
ax = axat(2, 3, 3, 4)
hb = ax.hexbin(d["ens"], y, gridsize=38, cmap=CMAP_SEQ, mincnt=1, linewidths=0.1,
               norm=PowerNorm(0.35))
ax.plot([0, 1], [0, 1], color=TERRA, lw=0.9, ls="--", zorder=3)
rho = spearmanr(d["ens"], y)[0]
ax.text(0.04, 0.93, "Spearman rho = %.3f\nn = %d" % (rho, len(y)), transform=ax.transAxes,
        fontsize=5.4, va="top", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C9D4D7", lw=0.5))
cb = fig.colorbar(hb, ax=ax, pad=0.02, aspect=22)
cb.set_label("peptides", fontsize=5.2); cb.ax.tick_params(labelsize=5.0)
ax.set_xlabel("Predicted prevalence"); ax.set_ylabel("Observed prevalence")
ax.set_xlim(0, 1); ax.set_ylim(0, 1)
panel_letter(ax, "I")

# ---------- J: genus x metric value-in-bubble ----------
ax = axat(3, 4, 0, 1)
genus_rows = [("CMV", "genus_Cytomegalovirus"), ("EBV", "genus_Lymphocryptovirus"),
              ("Entero", "genus_Enterovirus")]
mets_j = [("AUROC", 0.6, 1.0), ("MCC", 0.3, 0.7), ("rho", 0.4, 0.8), ("EF@10", 2.0, 6.0)]
mat = np.array([[fin[gk][mk] for mk, _, _ in mets_j] for _, gk in genus_rows], dtype=float)
for ri, (gl, gk) in enumerate(genus_rows):
    for ci, (mk, _, _) in enumerate(mets_j):
        v = mat[ri, ci]
        lo_, hi_ = mets_j[ci][1], mets_j[ci][2]
        t = np.clip((v - lo_) / (hi_ - lo_), 0, 1)
        s = 300 + t * 380
        ccol = CMAP_SEQ(0.15 + 0.8 * t)
        ax.scatter([ci], [ri], s=s, color=ccol, zorder=3, ec="white", lw=0.6)
        ax.text(ci, ri, "%.2f" % v, ha="center", va="center", fontsize=4.9,
                color=adapt_text(ccol), zorder=4)
ax.set_xticks(range(len(mets_j))); ax.set_xticklabels([m[0] for m in mets_j], fontsize=5.8)
ax.set_yticks(range(3)); ax.set_yticklabels([g for g, _ in genus_rows], fontsize=6.0)
ax.set_xlim(-0.5, 3.5); ax.set_ylim(2.6, -0.6)
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
ax.set_title("column-wise scaled", fontsize=4.8, color="#8A9BA1", loc="right", pad=1)
panel_letter(ax, "J")

# ---------- K: bootstrap dAUC forest ----------
ax = axat(3, 4, 1, 2)
base_list = [("RandomForest", d["rf"]), ("HistGradBoost", d["hgb"]),
             ("BepiPred-3.0", d["bp3"]), ("MHCFlurry", d["mhf"])]
names_k, pts, los, his, cols = [], [], [], [], []
for nm, p in base_list:
    pt, blo, bhi = boot_delta_auc(b, d["ens"], p, n_boot=200, seed=2)
    names_k.append(nm); pts.append(pt); los.append(blo); his.append(bhi)
    cols.append(TERRA if nm == "RandomForest" else (SLATE if nm == "HistGradBoost"
                else (GOLD if nm == "BepiPred-3.0" else ORANGE)))
delta_forest(ax, names_k, pts, los, his, colors=cols, fs_lab=5.4, fs_val=5.0)
ax.set_xlabel("Bootstrap dAUROC (ours - baseline), 95% CI", fontsize=6.2)
panel_letter(ax, "K")

# ---------- L: ECDF by class ----------
ax = axat(3, 4, 2, 3)
ecdf_plot(ax, [(d["ens"][b == 1], dict(color=INK, lw=1.5, ls="-", zorder=5, label="reactive")),
               (d["ens"][b == 0], dict(color=INK, lw=1.1, ls="--", zorder=4, label="non-reactive")),
               (d["rf"][b == 1], dict(color=TERRA, lw=1.3, ls="-", zorder=4, label="reactive (RF)")),
               (d["rf"][b == 0], dict(color=TERRA, lw=1.0, ls="--", zorder=3, label="non-react. (RF)"))], None)
legend_out(ax, y=0.99)
ax.set_xlabel("Predicted score"); ax.set_ylabel("ECDF")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(0, 1.02)
panel_letter(ax, "L")

def lift_curve100(ax, b, y, p, style, ks=np.linspace(0.01, 0.30, 30)):
    th_y = np.quantile(y, 0.90); ytop = (y >= th_y).astype(int)
    order = np.argsort(-p)
    cum = np.cumsum(ytop[order]) / max(ytop.sum(), 1) * 100.0
    n = len(y)
    ax.plot(ks * 100, np.interp(ks * n, np.arange(1, n + 1), cum), **pkw(style))

# ---------- M: cumulative gain (lift) ----------
ax = axat(3, 4, 3, 4)
ks_m = np.linspace(0.01, 0.30, 30)
for k, p in [("OURS", d["ens"]), ("RF", d["rf"])]:
    lift_curve100(ax, b, y, p, MODEL_STYLE[k], ks=ks_m)
ax.plot([1, 30], [1, 30], color=MIST, lw=0.7, ls="--", zorder=1)
ax.text(29, 27.5, "random", fontsize=5.0, color="#8A9BA1", ha="right")
legend_out(ax)
ax.set_xlabel("Top-K screened (%)"); ax.set_ylabel("Cumulative gain (% of actives)")
ax.set_xlim(1, 30); ax.set_ylim(1, 100)
panel_letter(ax, "M")

save_fig(fig, "Fig4_external_vrc2")
print("Fig4 v2 done")
