# -*- coding: utf-8 -*-
"""Fig7 (4x4, near-square) - Interpretability: the stable tower lens (M1),
physical concept mapping (M2), calibration/attribution decoupling (M3),
L1 surrogate rules (M4). Panel A spans 2x2.
Contexts: hfc (segment-grouped re-check), VRC2, CMV, EBV, Entero, MyImm.
Old-DNA VRC entries in A_/B_/D_/E_/F_ files are NOT used."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

set_style()
AT = jload(R + "/interp/A_attribution_tower_bio.json")   # hfc + MyImm (unchanged data)
V2 = jload(R + "/interp/vrc2_attribution.json")
VS = jload(R + "/interp/vrc2_shap.json")
FS = jload(R + "/interp/F_shap_summary.json")            # hfc + MyImm
HRC = jload(R + "/interp/hfc_recheck.json")
BC = jload(R + "/interp/B_concept_mapping.json")         # hfc + MyImm only
VC = jload(R + "/interp/vrc2_concept.json")
DC = jload(R + "/interp/D_calibration_delta.json")       # MyImm (VRC old, unused)
VD = jload(R + "/interp/vrc2_calibration_delta.json")
EL = jload(R + "/interp/E_l1_surrogate_rules.json")      # hfc + MyImm
VL = jload(R + "/interp/vrc2_l1_rules.json")
TOWERS = ["prot_t5_xl", "esm2_650M", "esm2_150M", "esm2_35M", "ankh_base", "esm2_3B"]
TSHORT = {"prot_t5_xl": "ProtT5-XL", "esm2_650M": "ESM2-650M", "esm2_150M": "ESM2-150M",
          "esm2_35M": "ESM2-35M", "ankh_base": "Ankh", "esm2_3B": "ESM2-3B"}

CTX = {}
CTX["hfc"] = HRC["grouped_trained_hfc_tower_profile"]
CTX["VRC2"] = V2["tower_profile_norm"]
for g, k in [("CMV", "Cytomegalovirus"), ("EBV", "Lymphocryptovirus"), ("Entero", "Enterovirus")]:
    CTX[g] = V2["per_genus"][k]["tower_profile_norm"]
CTX["MyImm"] = AT["MyImm"]["tower_profile_norm"]
CTXS = ["hfc", "VRC2", "CMV", "EBV", "Entero", "MyImm"]

fig = plt.figure(figsize=(11.6, 12.3))
gs = fig.add_gridspec(4, 4, figure=fig, left=0.075, right=0.985, top=0.972, bottom=0.042,
                      wspace=0.50, hspace=0.62)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

# ---------- A (2x2): tower x context value-in-bubble ----------
ax = axat(0, 2, 0, 2)
mat = np.array([[CTX[c][t] * 100 for c in CTXS] for t in TOWERS])
for ri, t in enumerate(TOWERS):
    for ci, c in enumerate(CTXS):
        v = mat[ri, ci]
        tt = (v - 5.0) / (45.0 - 5.0)
        s = 240 + tt * 640
        cc = CMAP_SEQ(0.12 + 0.85 * tt)
        ring = (t == "esm2_3B")
        ax.scatter([ci], [ri], s=s, color=cc, zorder=3, ec="white", lw=0.6)
        if ring:
            ax.scatter([ci], [ri], s=s * 1.14, fc="none", ec=GOLD, lw=1.1, zorder=5)
        ax.text(ci, ri, "%.0f" % v, ha="center", va="center", fontsize=5.4,
                color=adapt_text(cc), zorder=6)
ax.set_xticks(range(len(CTXS))); ax.set_xticklabels(CTXS, fontsize=6.4)
ax.set_yticks(range(len(TOWERS))); ax.set_yticklabels([TSHORT[t] for t in TOWERS], fontsize=6.2)
ax.set_xlim(-0.55, 5.55); ax.set_ylim(5.55, -0.55)
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
ax.text(0.99, 1.03, "IG share (%) - gold ring = esm2_3B lens", transform=ax.transAxes,
        ha="right", fontsize=5.4, color="#5A6A70")
panel_letter(ax, "A")

# ---------- B: IG vs SHAP ----------
ax = axat(0, 1, 2, 3)
IG = {"hfc": AT["hfc"]["tower_profile_norm"], "MyImm": AT["MyImm"]["tower_profile_norm"],
      "VRC2": V2["tower_profile_norm"]}
SH = {"hfc": FS["hfc"]["tower_profile_norm"], "MyImm": FS["MyImm"]["tower_profile_norm"],
      "VRC2": VS["tower_profile_norm"]}
RHOS = {"hfc": FS["hfc"]["ig_shap_spearman_concordance"],
        "MyImm": FS["MyImm"]["ig_shap_spearman_concordance"],
        "VRC2": VS["ig_shap_spearman"]}
for nm, c in [("hfc", INK), ("MyImm", TERRA), ("VRC2", TEAL)]:
    ax.scatter([IG[nm][t] * 100 for t in TOWERS], [SH[nm][t] * 100 for t in TOWERS],
               s=28, color=c, alpha=0.9, zorder=5, ec="white", lw=0.5,
               label="%s (rho=%.3f)" % (nm, RHOS[nm]))
lims = [5, 42]
ax.plot(lims, lims, color=MIST, lw=0.7, ls="--", zorder=1)
ax.set_xlabel("IG tower share (%)"); ax.set_ylabel("SHAP tower share (%)")
legend_out(ax, y=0.99)
ax.set_xlim(5, 42); ax.set_ylim(4.5, 42)
panel_letter(ax, "B")

# ---------- C: concept mapping ----------
ax = axat(0, 1, 3, 4)
props = ["LEN", "net_charge", "hydro", "arom", "polar"]
CON = [("VRC2", VC["top50_dims_mean_abs_corr_to_physics"], INK),
       ("hfc", BC["hfc"]["top50_dims_mean_abs_corr_to_physics"], TERRA),
       ("MyImm", BC["MyImm"]["top50_dims_mean_abs_corr_to_physics"], TEAL)]
x = np.arange(len(props))
for j, (nm, dct, c) in enumerate(CON):
    vs = [dct.get(p, 0.0) for p in props]
    ax.plot(x + (j - 1) * 0.16, vs, "o-", color=c, ms=3.6, lw=1.0, label=nm, alpha=0.9)
ax.set_xticks(x); ax.set_xticklabels(props, fontsize=5.8, rotation=12)
ax.set_ylabel("mean |corr| top-50 dims")
ax.legend(fontsize=5.0, loc="upper left")
ax.set_ylim(-0.012, 0.36)
panel_letter(ax, "C")

# ---------- D: calibration-move uniformity ----------
ax = axat(1, 2, 2, 3)
mv_v = [VD["calibration_move_towers_norm"][t] for t in TOWERS]
mv_m = [DC["MyImm"]["calibration_move_towers_norm"][t] for t in TOWERS]
x = np.arange(6)
ax.axhline(1 / 6, color=MIST, lw=0.8, ls="--", zorder=1)
ax.text(5.4, 1 / 6 + 0.0015, "uniform 1/6", fontsize=5.0, color="#8A9BA1", ha="right")
ax.scatter(x - 0.15, mv_v, s=30, color=INK, zorder=5, ec="white", lw=0.6, label="VRC2")
ax.scatter(x + 0.15, mv_m, s=30, color=TERRA, zorder=5, ec="white", lw=0.6, label="MyImm")
ax.set_xticks(x); ax.set_xticklabels([TSHORT[t] for t in TOWERS], fontsize=5.2, rotation=20, ha="right")
ax.set_ylabel("calibration move-norm (per tower)")
ax.legend(fontsize=5.2, loc="lower right")
ax.set_ylim(0.1645, 0.1685)
ax.text(0.02, 0.96, "mean |W|: 0.0083 to 0.0403 (x4.9)", transform=ax.transAxes,
        fontsize=5.0, va="top", color="#5A6A70")
panel_letter(ax, "D")

# ---------- E: attribution vs move overlap ----------
ax = axat(1, 2, 3, 4)
names_e = ["VRC2", "MyImm"]
vals_e = [VD["top200_attr_vs_move_overlap"], DC["MyImm"]["top200_attr_vs_top200_move_overlap"]]
rng_e = 200 * (200 / 6779.0)
ax.bar(names_e, vals_e, color=[INK, TERRA], width=0.5, zorder=2)
ax.axhline(rng_e, color=MIST, lw=0.9, ls="--", zorder=3)
ax.text(0.02, rng_e + 0.3, "random ~%.1f" % rng_e, fontsize=5.2, color="#8A9BA1",
        ha="left", transform=ax.get_yaxis_transform())
for i, v in enumerate(vals_e):
    ax.text(i, v + 0.2, str(v), ha="center", fontsize=6.0, color=[INK, TERRA][i])
ax.set_ylabel("top-200 overlap count")
ax.set_ylim(0, max(vals_e) + 3.5)
ax.set_xlabel("calibration-moved vs attribution-top dims", fontsize=6.2)
panel_letter(ax, "E")

# ---------- F: L1 surrogate fidelity ----------
ax = axat(2, 3, 0, 1)
rows_f = [("VRC2", VL["surrogate_AUROC_vs_model"], len(VL["nonzero_rules"]), INK),
          ("MyImm", EL["MyImm"]["surrogate_AUROC_vs_model"], len(EL["MyImm"]["nonzero_rules"]), TERRA),
          ("hfc", EL["hfc"]["surrogate_AUROC_vs_model"], len(EL["hfc"]["nonzero_rules"]), TEAL)]
rows_f.sort(key=lambda r: r[1])
for i, (nm, v, nr, c) in enumerate(rows_f):
    ax.plot([0.80, v], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
    ax.scatter([v], [i], s=46, color=c, zorder=5, ec="white", lw=0.6)
    ax.scatter([v], [i], s=100, fc="none", ec=GOLD, lw=1.0, zorder=6)
    ax.text(v + 0.004, i, "%.3f (%d rules)" % (v, nr), va="center", fontsize=5.4, color=c)
ax.set_yticks(range(len(rows_f))); ax.set_yticklabels([r[0] for r in rows_f], fontsize=6.0)
ax.set_xlim(0.80, 0.99); ax.set_xlabel("L1 surrogate fidelity (AUROC vs model)")
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "F")

# ---------- G: VRC2 top L1 rules ----------
ax = axat(2, 3, 1, 2)
rules = sorted(VL["nonzero_rules"].items(), key=lambda kv: abs(kv[1]))
names_g = [k for k, _ in rules]; vals_g = [v for _, v in rules]
cols_g = [TEAL if v > 0 else TERRA for v in vals_g]
ax.barh(range(len(rules)), vals_g, color=cols_g, alpha=0.8, height=0.62, zorder=2)
ax.axvline(0, color="#4A5B60", lw=0.8, zorder=3)
ax.set_yticks(range(len(rules))); ax.set_yticklabels(names_g, fontsize=5.4)
ax.set_xlabel("L1 rule weight (VRC2)", fontsize=6.2)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "G")

# ---------- H: per-genus 3B stability ----------
ax = axat(2, 3, 2, 3)
gens = ["VRC2", "CMV", "EBV", "Entero"]
for ci, c in enumerate(gens):
    prof = CTX[c]
    xs = np.arange(6)
    ax.plot(xs, [prof[t] * 100 for t in TOWERS], "o-", color=[INK, TEAL, GOLD, TERRA][ci],
            ms=3.4, lw=1.0, label=c, alpha=0.85)
i3b = TOWERS.index("esm2_3B")
ax.scatter([i3b], [CTX["Entero"]["esm2_3B"] * 100], s=120, fc="none", ec=GOLD, lw=1.3, zorder=6)
ax.text(i3b - 0.15, CTX["Entero"]["esm2_3B"] * 100 + 1.5, "Entero 41.3%", fontsize=5.0,
        va="bottom", ha="right", color=TERRA)
ax.set_xticks(xs); ax.set_xticklabels([TSHORT[t] for t in TOWERS], fontsize=5.0, rotation=20, ha="right")
ax.set_ylabel("IG share (%)")
ax.legend(fontsize=5.0, ncol=2, loc="upper left")
ax.set_ylim(4, 46)
panel_letter(ax, "H")

# ---------- I: hfc grouped vs row attribution ----------
ax = axat(2, 3, 3, 4)
row_prof = AT["hfc"]["tower_profile_norm"]
grp_prof = HRC["grouped_trained_hfc_tower_profile"]
x = np.arange(6)
ax.scatter(x - 0.15, [row_prof[t] * 100 for t in TOWERS], s=30, color=MIST, zorder=5,
           ec="white", lw=0.6, label="row-split trained")
ax.scatter(x + 0.15, [grp_prof[t] * 100 for t in TOWERS], s=30, color=INK, zorder=5,
           ec="white", lw=0.6, label="segment-grouped trained")
for i in range(6):
    ax.plot([i - 0.15, i + 0.15], [row_prof[TOWERS[i]] * 100, grp_prof[TOWERS[i]] * 100],
            color="#C9D4D7", lw=0.8, zorder=3)
rr = spearmanr([row_prof[t] for t in TOWERS], [grp_prof[t] for t in TOWERS])[0]
ax.text(0.97, 0.96, "profile rho = %.2f" % rr, transform=ax.transAxes, fontsize=5.2,
        va="top", ha="right",
        bbox=dict(boxstyle="round,pad=0.22", fc="white", ec="#C9D4D7", lw=0.4, alpha=0.9))
ax.set_xticks(x); ax.set_xticklabels([TSHORT[t] for t in TOWERS], fontsize=5.2, rotation=20, ha="right")
ax.set_ylabel("IG share (%)")
ax.legend(fontsize=5.0, loc="lower right", frameon=True, framealpha=0.9,
          facecolor="white", edgecolor="none")
ax.set_ylim(4, 42)
panel_letter(ax, "I")

# ---------- J: SHAP top-10 features ----------
ax = axat(3, 4, 0, 1)
top10 = VS["top30"][:10][::-1]
names_j = [t["feat"] for t in top10]
vals_j = [t["v"] for t in top10]
def tower_color(feat):
    tw = feat.split(":")[0]
    return {"prot_t5_xl": INK, "esm2_650M": TEAL, "esm2_150M": GOLD, "esm2_35M": MIST,
            "ankh_base": TERRA, "esm2_3B": "#1C2B33"}.get(tw, SLATE)
cols_j = [tower_color(f) for f in names_j]
ax.barh(range(10), vals_j, color=cols_j, alpha=0.85, height=0.62, zorder=2)
ax.set_yticks(range(10)); ax.set_yticklabels(names_j, fontsize=5.0)
ax.set_xlabel("mean |SHAP| (VRC2)", fontsize=6.2)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "J")

# ---------- K: MyImm L1 rules ----------
ax = axat(3, 4, 1, 2)
rules_m = sorted(EL["MyImm"]["nonzero_rules"].items(), key=lambda kv: abs(kv[1]))[-10:]
names_k = [k for k, _ in rules_m]; vals_k = [v for _, v in rules_m]
cols_k = [TEAL if v > 0 else TERRA for v in vals_k]
ax.barh(range(len(rules_m)), vals_k, color=cols_k, alpha=0.8, height=0.62, zorder=2)
ax.axvline(0, color="#4A5B60", lw=0.8, zorder=3)
ax.set_yticks(range(len(rules_m))); ax.set_yticklabels(names_k, fontsize=5.4)
ax.set_xlabel("L1 rule weight (MyImm)", fontsize=6.2)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "K")

# ---------- L: concept heat ----------
ax = axat(3, 4, 2, 3)
mat_l = np.array([[CON[0][1].get(p, 0.0) for p in props],
                  [CON[1][1].get(p, 0.0) for p in props],
                  [CON[2][1].get(p, 0.0) for p in props]])
im = ann_heat(ax, mat_l, ["VRC2", "hfc", "MyImm"], props, cmap=CMAP_SEQ, fs=5.2, fmt="%.2f")
cb = fig.colorbar(im, ax=ax, pad=0.02, aspect=18)
cb.ax.tick_params(labelsize=5.0)
panel_letter(ax, "L")

# ---------- M: context profile correlation ----------
ax = axat(3, 4, 3, 4)
cm = np.zeros((6, 6))
for i, ci in enumerate(CTXS):
    for j, cj in enumerate(CTXS):
        vi = [CTX[ci][t] for t in TOWERS]; vj = [CTX[cj][t] for t in TOWERS]
        cm[i, j] = np.corrcoef(vi, vj)[0, 1]
mask = np.triu(np.ones_like(cm, dtype=bool), 1)
cm_m = np.ma.array(cm, mask=mask)
im = ax.imshow(cm_m, cmap=CMAP_SEQ, vmin=0.90, vmax=1.0)
ax.set_xticks(range(6)); ax.set_xticklabels(CTXS, fontsize=5.0, rotation=35, ha="right")
ax.set_yticks(range(6)); ax.set_yticklabels(CTXS, fontsize=5.0)
for i in range(6):
    for j in range(6):
        if j <= i:
            ax.text(j, i, "%.3f" % cm[i, j], ha="center", va="center", fontsize=4.4,
                    color=adapt_text(CMAP_SEQ((cm[i, j] - 0.90) / 0.10)))
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
panel_letter(ax, "M")

save_fig(fig, "Fig7_interpretability")
print("Fig7 done")
