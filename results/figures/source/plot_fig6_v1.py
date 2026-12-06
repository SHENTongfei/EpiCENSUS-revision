# -*- coding: utf-8 -*-
"""Fig6 - Ablations & protocol anatomy (ablation only; baselines live in Figs 3-5).
3x4 grid, panel A spans 2x2.
Data: ablation_vrc2.json (vrc2, 3-seed mean+-std), ablation_p3.json (MyImm column
only - its VRC column predates the DNA-bug fix and is NOT used), internal_FINAL.json,
internal_grouped_fix.json, baselines_sklearn.json (row-split internal reference)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from matplotlib.lines import Line2D

set_style()
AV = jload(R + "/ablation_vrc2.json")     # corrected vrc2
AP = jload(R + "/ablation_p3.json")       # use MyImm column only
IF = jload(R + "/internal_FINAL.json")
IGF = jload(R + "/internal_grouped_fix.json")

def m(key, src, ds, metric="AUROC"):
    e = src[key][ds][metric]
    return e[0], e[1]

fig = plt.figure(figsize=(11.4, 10.2))
gs = fig.add_gridspec(3, 4, figure=fig, left=0.075, right=0.985, top=0.965, bottom=0.05,
                      wspace=0.50, hspace=0.55)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

TOWERS = ["prot_t5_xl", "esm2_650M", "esm2_150M", "esm2_35M", "ankh_base", "esm2_3B"]
TSHORT = {"prot_t5_xl": "ProtT5-XL", "esm2_650M": "ESM2-650M", "esm2_150M": "ESM2-150M",
          "esm2_35M": "ESM2-35M", "ankh_base": "Ankh", "esm2_3B": "ESM2-3B"}

# ---------- A (2x2): single-tower arena ----------
ax = axat(0, 2, 0, 2)
ys = []
for i, t in enumerate(sorted(TOWERS, key=lambda t: m("single_" + t, AV, "VRC")[0])):
    mv, sv = m("single_" + t, AV, "VRC")
    mm, sm = m("single_" + t, AP, "MyImm")
    ys.append(t)
    ax.errorbar(i - 0.17, mv, yerr=sv, fmt="o", color=INK, ms=6.5, mec="white", mew=0.7,
                elinewidth=1.0, capsize=2.2, zorder=5)
    ax.errorbar(i + 0.17, mm, yerr=sm, fmt="o", color=TERRA, ms=6.5, mec="white", mew=0.7,
                elinewidth=1.0, capsize=2.2, zorder=5, alpha=0.85)
fv, _ = m("full_p3", AV, "VRC")
fm, _ = m("full_p3", AP, "MyImm")
ax.axhline(fv, color=INK, lw=0.9, ls="--", zorder=3)
ax.axhline(fm, color=TERRA, lw=0.9, ls="--", zorder=3)
ax.text(len(ys) - 0.4, fv + 0.002, "full 6-tower (VRC2)", fontsize=5.4, color=INK, ha="right")
ax.text(len(ys) - 0.4, fm - 0.004, "full 6-tower (MyImm)", fontsize=5.4, color=TERRA, ha="right")
for i, t in enumerate(ys):
    mv, _ = m("single_" + t, AV, "VRC")
    ax.text(i, 0.665, "%.3f" % mv, ha="center", fontsize=5.2, color=INK)
    mm, _ = m("single_" + t, AP, "MyImm")
    ax.text(i, mm - 0.008, "%.3f" % mm, ha="center", fontsize=5.2, color=TERRA, va="top")
ax.set_xticks(range(len(ys)))
ax.set_xticklabels([TSHORT[t] for t in ys], fontsize=5.8, rotation=14)
hd = [Line2D([], [], marker="o", ls="none", mfc=INK, mec="white", ms=5.5, label="VRC2 (external)"),
      Line2D([], [], marker="o", ls="none", mfc=TERRA, mec="white", ms=5.5, label="MyImm (external)")]
ax.legend(handles=hd, loc="upper left", fontsize=5.6, bbox_to_anchor=(0, 1.05), ncol=2)
ax.set_ylabel("Single-tower AUROC (3-seed mean ± s.d.)")
ax.set_ylim(0.65, 0.90)
panel_letter(ax, "A")

# ---------- B/C: drop-one delta forests ----------
for (r, c, ds, src, tag) in [(0, 2, "VRC", AV, "VRC2"), (0, 3, "MyImm", AP, "MyImm")]:
    ax = axat(r, r + 1, c, c + 1)
    full_mean, _ = m("full_p3", src, ds)
    deltas, errs, cols = [], [], []
    names = []
    for t in sorted(TOWERS, key=lambda t: m("drop_" + t, src, ds)[0]):
        dm, de = m("drop_" + t, src, ds)
        deltas.append(dm - full_mean); errs.append(de); names.append(TSHORT[t])
        cols.append(TEAL if (dm - full_mean) > 0 else TERRA)
    ax.axvline(0, color="#4A5B60", lw=0.8, zorder=3)
    for i, (dv, er, cl) in enumerate(zip(deltas, errs, cols)):
        ax.barh(i, dv, color=cl, alpha=0.75, height=0.62, zorder=2)
        ax.errorbar(dv, i, xerr=er, fmt="none", ecolor="#4A5B60", elinewidth=0.7, capsize=1.6, zorder=4)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=5.4)
    ax.set_xlabel("dAUROC vs full", fontsize=6.2)
    ax.set_title(tag, fontsize=6.4, color="#4A5B60", loc="left", pad=2)
    ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
    ax.set_xlim(-0.012, 0.004) if tag == "VRC2" else ax.set_xlim(-0.008, 0.004)
panel_letter(axat(0, 1, 2, 3), "B")
panel_letter(axat(0, 1, 3, 4), "C")

# ---------- D: bio-feature ablation ----------
ax = axat(1, 2, 2, 3)
conds = [("full_nobio", "no bio"), ("full_p3", "invariant 27"), ("full_allbio", "all 30")]
pairs = [("VRC2", AV, "VRC", INK), ("MyImm", AP, "MyImm", TERRA)]
x = np.arange(3)
for j, (ds, src, key, c) in enumerate(pairs):
    vals = [m(cn, src, key)[0] for cn, _ in conds]
    errs = [m(cn, src, key)[1] for cn, _ in conds]
    ax.errorbar(x + (j - 0.5) * 0.14, vals, yerr=errs, fmt="o-", color=c, ms=5,
                mec="white", mew=0.6, elinewidth=0.8, capsize=2, label=ds, lw=1.2)
    for xi, v in zip(x, vals):
        ax.text(xi + (j - 0.5) * 0.14, v + 0.0012, "%.4f" % v, ha="center", fontsize=4.6, color=c)
ax.set_xticks(x); ax.set_xticklabels([nm for _, nm in conds], fontsize=6.0)
ax.set_ylim(0.878, 0.895); ax.set_ylabel("AUROC")
ax.legend(fontsize=5.4, loc="lower right")
panel_letter(ax, "D")

# ---------- E: rank loss ----------
ax = axat(1, 2, 3, 4)
x = np.arange(2)
for j, (ds, src, key, c) in enumerate(pairs):
    v0, e0 = m("plus_rank_pre", src, key) if "plus_rank_pre" in src else m("full_p3", src, key)
    v1, e1 = m("plus_rank", src, key)
    v2, e2 = m("full_p3", src, key)
    ax.errorbar([j - 0.16, j + 0.16], [v1, v2], yerr=[e1, e2], fmt="none",
                ecolor=c, elinewidth=0.9, capsize=2.5)
    ax.scatter([j - 0.16], [v1], s=42, color=c, ec="white", lw=0.6, zorder=5)
    ax.scatter([j + 0.16], [v2], s=42, color=c, ec="white", lw=0.6, zorder=5, alpha=0.75)
    ax.text(j - 0.16, v1 - 0.002, "%.4f" % v1, ha="center", va="top", fontsize=4.8, color=c)
    ax.text(j + 0.16, v2 + 0.002, "%.4f" % v2, ha="center", fontsize=4.8, color=c)
ax.set_xticks(range(2)); ax.set_xticklabels(["VRC2", "MyImm"], fontsize=6.4)
hd = [Line2D([], [], marker="o", ls="none", mfc="#555F63", mec="white", ms=5, label="P3 + rank aux"),
      Line2D([], [], marker="o", ls="none", mfc="#555F63", mec="white", ms=5, alpha=0.75, label="P3 final (no aux)")]
ax.legend(handles=hd, fontsize=5.2, loc="lower right")
ax.set_xlim(-0.6, 1.6); ax.set_ylim(0.878, 0.894); ax.set_ylabel("AUROC")
panel_letter(ax, "E")

# ---------- F: hybrid blend weights (internal) ----------
ax = axat(2, 3, 0, 1)
cands = [("mlp_fused_only", "fused-MLP only"), ("blend_0.5mlp_0.5drf", "50/50 MLP+DRF"),
         ("blend_0.6mlp_0.2hgb_0.2drf", "60/20/20"), ("blend_0.7mlp_0.15hgb_0.15drf", "70/15/15 (FINAL)")]
cands.sort(key=lambda kv: IF["candidates"][kv[0]]["AUROC"])
hero_band(ax, len(cands) - 1.45, len(cands) - 0.55, color=PALE_GOLD)
for i, (k, nm) in enumerate(cands):
    v = IF["candidates"][k]["AUROC"]
    best = (k == "blend_0.7mlp_0.15hgb_0.15drf")
    c = INK if best else SLATE
    ax.plot([0.850, v], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
    ax.scatter([v], [i], s=30 if best else 22, color=c, zorder=5, ec="white", lw=0.5)
    if best:
        ax.scatter([v], [i], s=72, fc="none", ec=GOLD, lw=1.1, zorder=6)
    ax.text(v + 0.0004, i, "%.4f" % v, va="center", fontsize=5.2, color=c)
ax.set_yticks(range(len(cands))); ax.set_yticklabels([nm for _, nm in cands], fontsize=5.6)
ax.set_xlim(0.850, 0.8645); ax.set_xlabel("AUROC (grouped OOF)")
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "F")

# ---------- G: tower scale vs single-tower AUROC ----------
ax = axat(2, 3, 1, 2)
SCALE = {"esm2_35M": 1, "esm2_150M": 2, "esm2_650M": 3, "ankh_base": 4, "prot_t5_xl": 5, "esm2_3B": 6}
for j, (ds, src, key, c) in enumerate(pairs):
    xs = [SCALE[t] + (j - 0.5) * 0.16 for t in TOWERS]
    vs = [m("single_" + t, src, key)[0] for t in TOWERS]
    ax.scatter(xs, vs, s=34, color=c, ec="white", lw=0.6, zorder=5, label=ds)
    ax.plot(sorted(xs), [v for _, v in sorted(zip(xs, vs))], color=c, lw=0.7, alpha=0.4, zorder=3)
ax.set_xticks(range(1, 7))
ax.set_xticklabels(["35M", "150M", "650M", "Ankh", "ProtT5", "3B"], fontsize=5.8)
ax.set_xlabel("Tower (approx. parameter scale)")
ax.set_ylabel("Single-tower AUROC")
ax.set_ylim(0.655, 0.885)
ax.legend(fontsize=5.4, loc="lower right")
panel_letter(ax, "G")

# ---------- H: row-split vs segment-grouped (honesty) ----------
ax = axat(2, 3, 2, 3)
row_rf = [r for r in jload(R + "/baselines_sklearn.json") if r["tag"].startswith("RandomForest_internal")][0]["AUROC"]
row_hgb = [r for r in jload(R + "/baselines_sklearn.json") if r["tag"].startswith("HistGradBoost_internal")][0]["AUROC"]
grp_blm = IGF["internal_grouped_honest"]["AUROC"]
grp_drf = jload(R + "/baseline_dolphyn_rf.json")["DolphynRF_grouped"]["AUROC"]
grp_hgb = IGF["grouped_baselines"]["HGB_comp21"]
pairs_h = [("comp21-RF", row_rf, None), ("comp21-HGB", row_hgb, grp_hgb),
           ("Dolphyn-RF", None, grp_drf), ("BLM 6-tower", None, grp_blm)]
ax.barh([3, 2, 1, 0],
        [row_rf - 0.0, row_hgb - grp_hgb, grp_drf - grp_drf, 0],
        height=0.01, alpha=0)  # spacing helper (invisible)
ax.scatter([0, 1], [row_rf, row_hgb], s=46, color=MIST, ec="white", lw=0.6, zorder=5)
ax.scatter([1, 2, 3], [grp_hgb, grp_drf, grp_blm], s=46, color=INK, ec="white", lw=0.6, zorder=5)
ax.plot([1, 1], [row_hgb, grp_hgb], color=MIST, lw=1.4, zorder=2)
ax.annotate("", xy=(1, grp_hgb + 0.004), xytext=(1, row_hgb - 0.004),
            arrowprops=dict(arrowstyle="-", color=MIST, lw=1.4), zorder=2)
ax.text(1.08, (row_hgb + grp_hgb) / 2, "-%.3f" % (row_hgb - grp_hgb), fontsize=5.4,
        va="center", color="#5A6A70")
ax.text(0, row_rf + 0.006, "%.4f" % row_rf, ha="center", fontsize=5.2, color="#8A9BA1")
ax.text(3, grp_blm + 0.006, "%.4f" % grp_blm, ha="center", fontsize=5.2, color=INK)
ax.text(2, grp_drf + 0.006, "%.4f" % grp_drf, ha="center", fontsize=5.2, color=INK)
ax.text(1, grp_hgb + 0.006, "%.4f" % grp_hgb, ha="center", fontsize=5.2, color=INK)
hd = [Line2D([], [], marker="o", ls="none", mfc=MIST, mec="white", ms=5.5, label="row-split CV (inflated)"),
      Line2D([], [], marker="o", ls="none", mfc=INK, mec="white", ms=5.5, label="segment-grouped CV (honest)")]
ax.legend(handles=hd, fontsize=5.2, loc="lower left", bbox_to_anchor=(0, 1.02))
ax.set_xticks([0, 1, 2, 3])
ax.set_xticklabels(["comp21-RF", "comp21-HGB", "Dolphyn-RF", "BLM 6-tower"], fontsize=5.6)
ax.set_ylim(0.76, 1.005); ax.set_ylabel("Internal AUROC")
ax.grid(axis="y", lw=0.3); ax.grid(axis="x", lw=0)
panel_letter(ax, "H")

# ---------- I: rho-side protocol ----------
ax = axat(2, 3, 3, 4)
conds = [("naive_pretrain_no_sp", "naive"), ("minus_pretrain_scratch", "scratch"), ("full_p3", "P3 final")]
x = np.arange(3)
for j, (ds, src, key, c) in enumerate(pairs):
    vals = []; errs = []
    for cn, _ in conds:
        if cn == "full_p3" or ("rho" in src[cn][key]):
            v, e = m(cn, src, key, "rho")
            vals.append(v); errs.append(e)
    ax.errorbar(x + (j - 0.5) * 0.14, vals, yerr=errs, fmt="o-", color=c, ms=5,
                mec="white", mew=0.6, elinewidth=0.8, capsize=2, label=ds, lw=1.2)
    for xi, v in zip(x, vals):
        ax.text(xi + (j - 0.5) * 0.14, v + 0.004, "%.3f" % v, ha="center", fontsize=4.6, color=c)
ax.set_xticks(x); ax.set_xticklabels([nm for _, nm in conds], fontsize=6.0)
ax.set_ylabel("Spearman rho")
ax.legend(fontsize=5.4, loc="upper left")
panel_letter(ax, "I")

save_fig(fig, "Fig6_ablations")
print("Fig6 done")
