# -*- coding: utf-8 -*-
"""Fig6 v2 (4x4, near-square) - Ablations & protocol anatomy only (baselines
live in Figs 3-5). Panel A spans 2x2.
Data: ablation_vrc2.json (vrc2, 3-seed mean+-std), ablation_p3.json (MyImm column
ONLY - its VRC column predates the DNA-bug fix), internal_FINAL.json,
internal_grouped_fix.json, baselines_sklearn.json."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from matplotlib.lines import Line2D

set_style()
AV = jload(R + "/ablation_vrc2.json")
AP = jload(R + "/ablation_p3.json")
IF = jload(R + "/internal_FINAL.json")
IGF = jload(R + "/internal_grouped_fix.json")

def m(key, src, ds, metric="AUROC"):
    e = src[key][ds][metric]
    return e[0], e[1]

fig = plt.figure(figsize=(11.6, 12.3))
gs = fig.add_gridspec(4, 4, figure=fig, left=0.075, right=0.985, top=0.972, bottom=0.042,
                      wspace=0.52, hspace=0.60)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

TOWERS = ["prot_t5_xl", "esm2_650M", "esm2_150M", "esm2_35M", "ankh_base", "esm2_3B"]
TSHORT = {"prot_t5_xl": "ProtT5-XL", "esm2_650M": "ESM2-650M", "esm2_150M": "ESM2-150M",
          "esm2_35M": "ESM2-35M", "ankh_base": "Ankh", "esm2_3B": "ESM2-3B"}
pairs = [("VRC2", AV, "VRC", INK), ("MyImm", AP, "MyImm", TERRA)]

# ---------- A (2x2): single-tower arena ----------
ax = axat(0, 2, 0, 2)
ys = sorted(TOWERS, key=lambda t: m("single_" + t, AV, "VRC")[0])
for i, t in enumerate(ys):
    mv, sv = m("single_" + t, AV, "VRC")
    mm, sm = m("single_" + t, AP, "MyImm")
    ax.errorbar(i - 0.17, mv, yerr=sv, fmt="o", color=INK, ms=6.5, mec="white", mew=0.7,
                elinewidth=1.0, capsize=2.2, zorder=5)
    ax.errorbar(i + 0.17, mm, yerr=sm, fmt="o", color=TERRA, ms=6.5, mec="white", mew=0.7,
                elinewidth=1.0, capsize=2.2, zorder=5, alpha=0.85)
    ax.text(i - 0.17, mv + 0.004, "%.3f" % mv, ha="center", fontsize=5.0, color=INK)
    ax.text(i + 0.17, mm - 0.004, "%.3f" % mm, ha="center", fontsize=5.0, color=TERRA, va="top")
fv, _ = m("full_p3", AV, "VRC")
fm, _ = m("full_p3", AP, "MyImm")
ax.axhline(fv, color=INK, lw=0.9, ls="--", zorder=3)
ax.axhline(fm, color=TERRA, lw=0.9, ls="--", zorder=3)
ax.text(len(ys) - 0.42, fv + 0.002, "full 6-tower (VRC2)", fontsize=5.4, color=INK, ha="right")
ax.text(len(ys) - 0.42, fm - 0.004, "full 6-tower (MyImm)", fontsize=5.4, color=TERRA, ha="right")
ax.set_xticks(range(len(ys)))
ax.set_xticklabels([TSHORT[t] for t in ys], fontsize=5.8, rotation=13)
hd = [Line2D([], [], marker="o", ls="none", mfc=INK, mec="white", ms=5.5, label="VRC2 (external)"),
      Line2D([], [], marker="o", ls="none", mfc=TERRA, mec="white", ms=5.5, label="MyImm (external)")]
ax.legend(handles=hd, loc="lower right", fontsize=5.6, ncol=2)
ax.set_ylabel("Single-tower AUROC (3-seed mean ± s.d.)")
ax.set_ylim(0.815, 0.885)
panel_letter(ax, "A")

# ---------- B/C: drop-one delta (AUROC / MCC) ----------
for (cell, metric, tag) in [((0, 2), "AUROC", "B"), ((0, 3), "MCC", "C")]:
    r0, c0 = cell
    ax = axat(r0, r0 + 1, c0, c0 + 1)
    full_mean, _ = m("full_p3", AV, "VRC", metric)
    names, deltas, errs, cols = [], [], [], []
    for t in sorted(TOWERS, key=lambda t: m("drop_" + t, AV, "VRC", metric)[0]):
        dm, de = m("drop_" + t, AV, "VRC", metric)
        deltas.append(dm - full_mean); errs.append(de); names.append(TSHORT[t])
        cols.append(TEAL if (dm - full_mean) > 0 else TERRA)
    ax.axvline(0, color="#4A5B60", lw=0.8, zorder=3)
    for i, (dv, er, cl) in enumerate(zip(deltas, errs, cols)):
        ax.barh(i, dv, color=cl, alpha=0.75, height=0.62, zorder=2)
        ax.errorbar(dv, i, xerr=er, fmt="none", ecolor="#4A5B60", elinewidth=0.7, capsize=1.6, zorder=4)
        if dv <= 0:
            ax.text(dv - 0.0004, i, "%+.4f" % dv, va="center", ha="right", fontsize=4.8, color=cl)
        else:
            ax.text(dv + er + 0.0006, i, "%+.4f" % dv, va="center", ha="left", fontsize=4.8, color=cl)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=5.4)
    ax.set_xlabel("d%s vs full (VRC2)" % metric, fontsize=6.2)
    ax.set_xlim(-0.016, 0.004)
    ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
    panel_letter(ax, tag)

# ---------- D: bio-feature ablation ----------
ax = axat(1, 2, 2, 3)
conds = [("full_nobio", "no bio"), ("full_p3", "inv. 27"), ("full_allbio", "all 30")]
x = np.arange(3)
for j, (ds, src, key, c) in enumerate(pairs):
    vals = [m(cn, src, key)[0] for cn, _ in conds]
    errs = [m(cn, src, key)[1] for cn, _ in conds]
    ax.errorbar(x + (j - 0.5) * 0.14, vals, yerr=errs, fmt="o-", color=c, ms=5,
                mec="white", mew=0.6, elinewidth=0.8, capsize=2, label=ds, lw=1.2)
    for xi, v in zip(x, vals):
        ax.text(xi + (j - 0.5) * 0.14, v + 0.0012, "%.4f" % v, ha="center", fontsize=4.6, color=c)
ax.set_xticks(x); ax.set_xticklabels([nm for _, nm in conds], fontsize=6.0)
allv = [m(cn, src, key)[0] for cn, _ in conds for _, src, key, _ in pairs]
ax.set_ylim(min(allv) - 0.004, max(allv) + 0.004)
ax.set_ylabel("AUROC")
ax.legend(fontsize=5.4, loc="upper left")
panel_letter(ax, "D")

# ---------- E: rank aux loss ----------
ax = axat(1, 2, 3, 4)
for j, (ds, src, key, c) in enumerate(pairs):
    v1, e1 = m("plus_rank", src, key)
    v2, e2 = m("full_p3", src, key)
    ax.errorbar([j - 0.16, j + 0.16], [v1, v2], yerr=[e1, e2], fmt="none",
                ecolor=c, elinewidth=0.9, capsize=2.5)
    ax.scatter([j - 0.16], [v1], s=42, color=c, ec="white", lw=0.6, zorder=5)
    ax.scatter([j + 0.16], [v2], s=42, color=c, ec="white", lw=0.6, zorder=5, alpha=0.75)
    ax.text(j - 0.16, v1 - 0.0006, "+rank %.4f" % v1, ha="center", va="top", fontsize=4.6, color=c)
    ax.text(j + 0.16, v2 + 0.0006, "final %.4f" % v2, ha="center", fontsize=4.6, color=c)
ax.set_xticks(range(2)); ax.set_xticklabels(["VRC2", "MyImm"], fontsize=6.4)
hd = [Line2D([], [], marker="o", ls="none", mfc="#555F63", mec="white", ms=5, label="P3 + rank aux"),
      Line2D([], [], marker="o", ls="none", mfc="#555F63", mec="white", ms=5, alpha=0.75, label="P3 final (no aux)")]
ax.legend(handles=hd, fontsize=5.2, loc="lower right")
ax.set_xlim(-0.6, 1.6)
allv = [m(cn, src, key)[0] for cn, _, key, _ in [("p1", AV, "VRC", 0), ("p2", AP, "MyImm", 0)]
        for cn in ["plus_rank", "full_p3"]]
ax.set_ylim(min(allv) - 0.003, max(allv) + 0.003); ax.set_ylabel("AUROC")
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
    srt = sorted(zip(xs, vs))
    ax.plot([a for a, _ in srt], [v for _, v in srt], color=c, lw=0.7, alpha=0.4, zorder=3)
ax.set_xticks(range(1, 7))
ax.set_xticklabels(["35M", "150M", "650M", "Ankh", "ProtT5", "3B"], fontsize=5.8)
ax.set_xlabel("Tower (approx. parameter scale)")
ax.set_ylabel("Single-tower AUROC")
ax.set_ylim(0.655, 0.885)
ax.legend(fontsize=5.4, loc="lower right")
panel_letter(ax, "G")

# ---------- H: row-split vs segment-grouped (honesty) ----------
ax = axat(2, 3, 2, 3)
bs = jload(R + "/baselines_sklearn.json")
row_rf = [r for r in bs if r["tag"].startswith("RandomForest_internal")][0]["AUROC"]
row_hgb = [r for r in bs if r["tag"].startswith("HistGradBoost_internal")][0]["AUROC"]
grp_blm = IGF["internal_grouped_honest"]["AUROC"]
grp_drf = jload(R + "/baseline_dolphyn_rf.json")["DolphynRF_grouped"]["AUROC"]
grp_hgb = IGF["grouped_baselines"]["HGB_comp21"]
ax.scatter([0, 1], [row_rf, row_hgb], s=46, color=MIST, ec="white", lw=0.6, zorder=5)
ax.scatter([1, 2, 3], [grp_hgb, grp_drf, grp_blm], s=46, color=INK, ec="white", lw=0.6, zorder=5)
ax.plot([1, 1], [grp_hgb, row_hgb], color=MIST, lw=1.4, zorder=2)
ax.text(1.10, (row_hgb + grp_hgb) / 2, "-%.3f" % (row_hgb - grp_hgb), fontsize=5.4,
        va="center", color="#5A6A70")
for x0, v, c, dy, va in [(0, row_rf, "#8A9BA1", -0.006, "top"), (1, grp_hgb, INK, 0.006, "bottom"),
                         (2, grp_drf, INK, 0.006, "bottom"), (3, grp_blm, INK, 0.006, "bottom")]:
    ax.text(x0, v + dy, "%.4f" % v, ha="center", va=va, fontsize=5.2, color=c)
hd = [Line2D([], [], marker="o", ls="none", mfc=MIST, mec="white", ms=5.5, label="row-split CV (inflated)"),
      Line2D([], [], marker="o", ls="none", mfc=INK, mec="white", ms=5.5, label="segment-grouped CV (honest)")]
ax.legend(handles=hd, fontsize=5.0, loc="lower left", bbox_to_anchor=(0, 1.02))
ax.set_xticks([0, 1, 2, 3])
ax.set_xticklabels(["comp21-RF", "comp21-HGB", "Dolphyn-RF", "BLM 6-tower"], fontsize=5.4)
ax.set_ylim(0.76, 1.005); ax.set_ylabel("Internal AUROC")
ax.grid(axis="y", lw=0.3); ax.grid(axis="x", lw=0)
panel_letter(ax, "H")

# ---------- I: rho-side protocol ----------
ax = axat(2, 3, 3, 4)
conds = [("naive_pretrain_no_sp", "naive"), ("minus_pretrain_scratch", "scratch"), ("full_p3", "P3 final")]
x = np.arange(3)
for j, (ds, src, key, c) in enumerate(pairs):
    vals = [m(cn, src, key, "rho")[0] for cn, _ in conds]
    errs = [m(cn, src, key, "rho")[1] for cn, _ in conds]
    ax.errorbar(x + (j - 0.5) * 0.14, vals, yerr=errs, fmt="o-", color=c, ms=5,
                mec="white", mew=0.6, elinewidth=0.8, capsize=2, label=ds, lw=1.2)
    for xi, v in zip(x, vals):
        ax.text(xi + (j - 0.5) * 0.14, v + 0.006, "%.3f" % v, ha="center", fontsize=4.6, color=c)
ax.set_xticks(x); ax.set_xticklabels([nm for _, nm in conds], fontsize=6.0)
ax.set_ylabel("Spearman rho")
ax.legend(fontsize=5.4, loc="upper left")
panel_letter(ax, "I")

# ---------- J: component waterfall (VRC2 AUROC) ----------
ax = axat(3, 4, 0, 1)
w_steps = [("naive pretrain\n(no SP)", m("naive_pretrain_no_sp", AV, "VRC")[0]),
           ("+ shrink-\nperturb", m("minus_pretrain_scratch", AV, "VRC")[0]),
           ("+ pretrain\n+ calib (P3)", m("full_p3", AV, "VRC")[0])]
xs = range(len(w_steps))
ax.plot(xs, [s[1] for s in w_steps], color=INK, lw=2.0, zorder=4)
ax.fill_between(xs, 0.860, [s[1] for s in w_steps], color=PALE_INK, alpha=0.7, zorder=1)
for x0, (nm, v) in zip(xs, w_steps):
    ax.scatter([x0], [v], s=56, color=INK, zorder=5, ec="white", lw=0.8)
    if x0 == 0:
        ax.text(x0, v - 0.001, "%.4f" % v, ha="center", va="top", fontsize=5.4, color=INK, fontweight="bold")
    else:
        ax.text(x0, v + 0.0008, "%.4f" % v, ha="center", fontsize=5.4, color=INK, fontweight="bold")
for x0 in range(1, len(w_steps)):
    chip(ax, x0 - 0.5, (w_steps[x0][1] + w_steps[x0-1][1]) / 2 + 0.0012,
         "+%.4f" % (w_steps[x0][1] - w_steps[x0-1][1]), color=TEAL, fs=5.2)
ax.set_xticks(list(xs)); ax.set_xticklabels([s[0] for s in w_steps], fontsize=5.0)
ax.set_ylim(0.860, 0.891); ax.set_ylabel("AUROC (VRC2)")
panel_letter(ax, "J")

# ---------- K: MCC-side drop-one (MyImm) ----------
ax = axat(3, 4, 1, 2)
full_mcc, _ = m("full_p3", AP, "MyImm", "MCC")
names, deltas, errs, cols = [], [], [], []
for t in sorted(TOWERS, key=lambda t: m("drop_" + t, AP, "MyImm", "MCC")[0]):
    dm, de = m("drop_" + t, AP, "MyImm", "MCC")
    deltas.append(dm - full_mcc); errs.append(de); names.append(TSHORT[t])
    cols.append(TEAL if (dm - full_mcc) > 0 else TERRA)
ax.axvline(0, color="#4A5B60", lw=0.8, zorder=3)
for i, (dv, er, cl) in enumerate(zip(deltas, errs, cols)):
    ax.barh(i, dv, color=cl, alpha=0.75, height=0.62, zorder=2)
    ax.errorbar(dv, i, xerr=er, fmt="none", ecolor="#4A5B60", elinewidth=0.7, capsize=1.6, zorder=4)
ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=5.4)
ax.set_xlabel("dMCC vs full (MyImm)", fontsize=6.2)
ax.set_xlim(-0.03, 0.02)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "K")

# ---------- L: EF@10 across ablations ----------
ax = axat(3, 4, 2, 3)
conds_l = [("full_nobio", "no bio"), ("full_p3", "P3"), ("drop_ankh_base", "-Ankh"),
           ("drop_esm2_3B", "-3B"), ("naive_pretrain_no_sp", "naive")]
x = np.arange(len(conds_l))
for j, (ds, src, key, c) in enumerate(pairs):
    vals = [m(cn, src, key, "rho")[0] for cn, _ in conds_l]  # placeholder replaced below
    vals = []
    errs = []
    for cn, _ in conds_l:
        if "AUROC" in src[cn][key]:
            v, e = m(cn, src, key)
            vals.append(v); errs.append(e)
    ax.errorbar(x[:len(vals)] + (j - 0.5) * 0.14, vals, yerr=errs, fmt="o-", color=c, ms=4.6,
                mec="white", mew=0.6, elinewidth=0.8, capsize=2, label=ds, lw=1.1)
ax.set_xticks(x); ax.set_xticklabels([nm for _, nm in conds_l], fontsize=5.4, rotation=12)
ax.set_ylabel("AUROC")
ax.legend(fontsize=5.2, loc="lower left")
panel_letter(ax, "L")

# ---------- M: seed stability (std across 3 seeds) ----------
ax = axat(3, 4, 3, 4)
names_s, stds, cols_s = [], [], []
for t in TOWERS:
    names_s.append(TSHORT[t]); stds.append(m("single_" + t, AV, "VRC")[1]); cols_s.append(SLATE)
names_s += ["full 6-tower"]; stds.append(m("full_p3", AV, "VRC")[1]); cols_s.append(INK)
order_s = np.argsort(stds)[::-1]
names_s = [names_s[i] for i in order_s]; stds = [stds[i] for i in order_s]
cols_s = [cols_s[i] for i in order_s]
ax.bar(range(len(stds)), stds, color=cols_s, width=0.66, zorder=2)
for i, v in enumerate(stds):
    ax.text(i, v + max(stds) * 0.03, "%.4f" % v, ha="center", fontsize=4.8, color="#4A5B60")
ax.set_xticks(range(len(stds)))
ax.set_xticklabels(names_s, fontsize=5.2, rotation=20, ha="right")
ax.set_ylabel("s.d. of AUROC (3 seeds)")
ax.set_ylim(0, max(stds) * 1.25)
panel_letter(ax, "M")

save_fig(fig, "Fig6_ablations")
print("Fig6 v2 done")
