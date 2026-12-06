# -*- coding: utf-8 -*-
"""Fig7 v3 (5x5) - Interpretability, model = EpiCENSUS.
A tower x context bubble 3x3 | B IG-SHAP 2x2 | C concept 1x2 |
D genus stability 1x2, E move-norm, F overlap, G L1 fidelity |
H VRC2 rules 1x2, I context corr 1x2, J SHAP top-10."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from matplotlib.lines import Line2D

set_style()
AT = jload(R + "/interp/A_attribution_tower_bio.json")
V2 = jload(R + "/interp/vrc2_attribution.json")
VS = jload(R + "/interp/vrc2_shap.json")
FS = jload(R + "/interp/F_shap_summary.json")
HRC = jload(R + "/interp/hfc_recheck.json")
BC = jload(R + "/interp/B_concept_mapping.json")
VC = jload(R + "/interp/vrc2_concept.json")
DC = jload(R + "/interp/D_calibration_delta.json")
VD = jload(R + "/interp/vrc2_calibration_delta.json")
EL = jload(R + "/interp/E_l1_surrogate_rules.json")
VL = jload(R + "/interp/vrc2_l1_rules.json")
TOWERS = ["prot_t5_xl", "esm2_650M", "esm2_150M", "esm2_35M", "ankh_base", "esm2_3B"]

CTX = {}
CTX["hfc"] = HRC["grouped_trained_hfc_tower_profile"]
CTX["VRC2"] = V2["tower_profile_norm"]
for g, k in [("CMV", "Cytomegalovirus"), ("EBV", "Lymphocryptovirus"), ("Ent", "Enterovirus")]:
    CTX[g] = V2["per_genus"][k]["tower_profile_norm"]
CTX["MyI"] = AT["MyImm"]["tower_profile_norm"]
CTXS = ["hfc", "VRC2", "CMV", "EBV", "Ent", "MyI"]

fig = plt.figure(figsize=(13.6, 14.5))
gs = fig.add_gridspec(5, 5, figure=fig, left=0.062, right=0.988, top=0.978, bottom=0.034,
                      wspace=0.46, hspace=0.58)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

# ---------- A (3x3): tower x context bubble hero ----------
ax = axat(0, 3, 0, 3)
mat = np.array([[CTX[c][t] * 100 for c in CTXS] for t in TOWERS])
for ri, t in enumerate(TOWERS):
    for ci, c in enumerate(CTXS):
        v = mat[ri, ci]
        tt = (v - 5.0) / (45.0 - 5.0)
        s = 900 + tt * 2900
        cc = CMAP_SEQ(0.12 + 0.85 * tt)
        ring = (t == "esm2_3B")
        ax.scatter([ci], [ri], s=s, color=cc, zorder=3, ec="white", lw=0.8)
        if ring:
            ax.scatter([ci], [ri], s=s * 1.10, fc="none", ec=GOLD, lw=1.4, zorder=5)
        ax.text(ci, ri, "%.0f" % v, ha="center", va="center", fontsize=9.5,
                color=adapt_text(cc), zorder=6)
ax.set_xticks(range(len(CTXS))); ax.set_xticklabels(CTXS, fontsize=9.7)
ax.set_yticks(range(len(TOWERS))); ax.set_yticklabels([TA[t] for t in TOWERS], fontsize=9.5)
ax.set_xlim(-0.55, 5.55); ax.set_ylim(5.55, -0.55)
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
ax.text(0.99, 1.02, "IG share (%) - gold ring = 3B lens", transform=ax.transAxes,
        ha="right", fontsize=8.1, color="#5A6A70")
panel_letter(ax, "A", dx=-0.045)

# ---------- B (2x2): IG vs SHAP ----------
ax = axat(0, 2, 3, 5)
IG = {"hfc": AT["hfc"]["tower_profile_norm"], "MyI": AT["MyImm"]["tower_profile_norm"],
      "VRC2": V2["tower_profile_norm"]}
SH = {"hfc": FS["hfc"]["tower_profile_norm"], "MyI": FS["MyImm"]["tower_profile_norm"],
      "VRC2": VS["tower_profile_norm"]}
RH = {"hfc": FS["hfc"]["ig_shap_spearman_concordance"],
      "MyI": FS["MyImm"]["ig_shap_spearman_concordance"],
      "VRC2": VS["ig_shap_spearman"]}
for nm, c in [("hfc", INK), ("MyI", TERRA), ("VRC2", TEAL)]:
    ax.scatter([IG[nm][t] * 100 for t in TOWERS], [SH[nm][t] * 100 for t in TOWERS],
               s=32, color=c, alpha=0.9, zorder=5, ec="white", lw=0.5,
               label="%s (rho=%.3f)" % (nm, RH[nm]))
lims = [5, 42]
ax.plot(lims, lims, color=MIST, lw=0.7, ls="--", zorder=1)
ax.set_xlabel("IG tower share (%)"); ax.set_ylabel("SHAP tower share (%)")
legend_out(ax, y=0.99)
ax.set_xlim(5, 42); ax.set_ylim(4.5, 42)
panel_letter(ax, "B", dx=-0.075)

# ---------- C (1x2): concept lines ----------
ax = axat(2, 3, 3, 5)
props = ["LEN", "charge", "hydro", "arom", "polar"]
CON = [("VRC2", VC["top50_dims_mean_abs_corr_to_physics"], INK),
       ("hfc", BC["hfc"]["top50_dims_mean_abs_corr_to_physics"], TERRA),
       ("MyI", BC["MyImm"]["top50_dims_mean_abs_corr_to_physics"], TEAL)]
x = np.arange(len(props))
for j, (nm, dct, c) in enumerate(CON):
    vs = [dct.get(p, 0.0) for p in props]
    ax.plot(x + (j - 1) * 0.16, vs, "o-", color=c, ms=4.0, lw=1.1, label=nm, alpha=0.9)
ax.set_xticks(x); ax.set_xticklabels(props, fontsize=8.4)
ax.set_ylabel("mean |corr| top-50 dims")
ax.legend(fontsize=7.3, loc="upper left")
ax.set_ylim(-0.012, 0.36)
panel_letter(ax, "C", dx=-0.075)

# ---------- D (1x2): per-genus stability ----------
ax = axat(3, 4, 0, 2)
gens = ["VRC2", "CMV", "EBV", "Ent"]
for ci, c in enumerate(gens):
    prof = CTX[c]
    xs = np.arange(6)
    ax.plot(xs, [prof[t] * 100 for t in TOWERS], "o-", color=[INK, TEAL, GOLD, TERRA][ci],
            ms=4.0, lw=1.1, label=c, alpha=0.85)
i3b = TOWERS.index("esm2_3B")
ax.scatter([i3b], [CTX["Ent"]["esm2_3B"] * 100], s=140, fc="none", ec=GOLD, lw=1.3, zorder=6)
ax.text(i3b - 0.15, CTX["Ent"]["esm2_3B"] * 100 + 1.8, "Ent 41.3%", fontsize=7.3,
        va="bottom", ha="right", color=TERRA)
ax.set_xticks(xs); ax.set_xticklabels([TA[t] for t in TOWERS], fontsize=7.8)
ax.set_ylabel("IG share (%)")
ax.legend(fontsize=7.3, ncol=2, loc="upper left")
ax.set_ylim(4, 46)
panel_letter(ax, "D", dx=-0.115)

# ---------- E: move-norm ----------
ax = axat(3, 4, 2, 3)
mv_v = [VD["calibration_move_towers_norm"][t] for t in TOWERS]
mv_m = [DC["MyImm"]["calibration_move_towers_norm"][t] for t in TOWERS]
x = np.arange(6)
ax.axhline(1 / 6, color=MIST, lw=0.8, ls="--", zorder=1)
ax.text(5.4, 1 / 6 + 0.0002, "uniform 1/6", fontsize=7.0, color="#8A9BA1", ha="right")
ax.scatter(x - 0.15, mv_v, s=32, color=INK, zorder=5, ec="white", lw=0.6, label="VRC2")
ax.scatter(x + 0.15, mv_m, s=32, color=TERRA, zorder=5, ec="white", lw=0.6, label="MyI")
ax.set_xticks(x); ax.set_xticklabels([TA[t] for t in TOWERS], fontsize=7.6, rotation=30, ha="right")
ax.set_ylabel("move-norm per tower")
ax.legend(fontsize=7.0, loc="lower right")
ax.set_ylim(0.1645, 0.1685)
ax.text(0.02, 0.96, "|W|: 0.008 to 0.040 (x4.9)", transform=ax.transAxes,
        fontsize=7.0, va="top", color="#5A6A70")
panel_letter(ax, "E", dx=-0.20)

# ---------- F: overlap counts ----------
ax = axat(3, 4, 3, 4)
names_e = ["VRC2", "MyI"]
vals_e = [VD["top200_attr_vs_move_overlap"], DC["MyImm"]["top200_attr_vs_top200_move_overlap"]]
rng_e = 200 * (200 / 6779.0)
ax.bar(names_e, vals_e, color=[INK, TERRA], width=0.5, zorder=2)
ax.axhline(rng_e, color=MIST, lw=0.9, ls="--", zorder=3)
ax.text(0.02, rng_e + 0.3, "random ~%.1f" % rng_e, fontsize=7.0, color="#8A9BA1",
        ha="left", transform=ax.get_yaxis_transform())
for i, v in enumerate(vals_e):
    ax.text(i, v + 0.2, str(v), ha="center", fontsize=8.4, color=[INK, TERRA][i])
ax.set_ylabel("top-200 overlap count")
ax.set_ylim(0, max(vals_e) + 3.5)
ax.set_xlabel("moved vs attribution-top dims", fontsize=8.6)
panel_letter(ax, "F", dx=-0.20)

# ---------- G: L1 fidelity ----------
ax = axat(3, 4, 4, 5)
rows_f = [("VRC2", VL["surrogate_AUROC_vs_model"], len(VL["nonzero_rules"]), INK),
          ("MyI", EL["MyImm"]["surrogate_AUROC_vs_model"], len(EL["MyImm"]["nonzero_rules"]), TERRA),
          ("hfc", EL["hfc"]["surrogate_AUROC_vs_model"], len(EL["hfc"]["nonzero_rules"]), TEAL)]
rows_f.sort(key=lambda r: r[1])
for i, (nm, v, nr, c) in enumerate(rows_f):
    ax.plot([0.80, v], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
    ax.scatter([v], [i], s=50, color=c, zorder=5, ec="white", lw=0.6)
    ax.scatter([v], [i], s=110, fc="none", ec=GOLD, lw=1.0, zorder=6)
    ax.text(v + 0.012, i, "%.3f (%d)" % (v, nr), va="center", fontsize=7.3, color=c, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none", alpha=0.92))
ax.set_yticks(range(len(rows_f))); ax.set_yticklabels([r[0] for r in rows_f], fontsize=8.4)
ax.set_xlim(0.80, 0.99); ax.set_xlabel("L1 fidelity (AUROC)", fontsize=8.6)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "G", dx=-0.20)

# ---------- H (1x2): VRC2 L1 rules ----------
ax = axat(4, 5, 0, 2)
rules = sorted(VL["nonzero_rules"].items(), key=lambda kv: abs(kv[1]))
names_g = [k for k, _ in rules]; vals_g = [v for _, v in rules]
cols_g = [TEAL if v > 0 else TERRA for v in vals_g]
ax.barh(range(len(rules)), vals_g, color=cols_g, alpha=0.8, height=0.62, zorder=2)
ax.axvline(0, color="#4A5B60", lw=0.8, zorder=3)
ax.set_yticks(range(len(rules))); ax.set_yticklabels(names_g, fontsize=7.8)
ax.set_xlabel("L1 rule weight (VRC2)", fontsize=8.6)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "H", dx=-0.115)

# ---------- I (1x2): context corr lower-triangle ----------
ax = axat(4, 5, 2, 4)
cm = np.zeros((6, 6))
for i, ci in enumerate(CTXS):
    for j, cj in enumerate(CTXS):
        vi = [CTX[ci][t] for t in TOWERS]; vj = [CTX[cj][t] for t in TOWERS]
        cm[i, j] = np.corrcoef(vi, vj)[0, 1]
mask = np.triu(np.ones_like(cm, dtype=bool), 1)
cm_m = np.ma.array(cm, mask=mask)
im = ax.imshow(cm_m, cmap=CMAP_SEQ, vmin=0.90, vmax=1.0)
ax.set_xticks(range(6)); ax.set_xticklabels(CTXS, fontsize=7.6, rotation=35, ha="right")
ax.set_yticks(range(6)); ax.set_yticklabels(CTXS, fontsize=7.6)
for i in range(6):
    for j in range(6):
        if j <= i:
            ax.text(j, i, "%.3f" % cm[i, j], ha="center", va="center", fontsize=6.8,
                    color=adapt_text(CMAP_SEQ((cm[i, j] - 0.90) / 0.10)))
ax.grid(False)
for sp in ax.spines.values(): sp.set_visible(False)
panel_letter(ax, "I", dx=-0.075)

# ---------- J: SHAP top-10 ----------
ax = axat(4, 5, 4, 5)
top10 = VS["top30"][:10][::-1]
names_j = [t["feat"] for t in top10]
vals_j = [t["v"] for t in top10]
def tower_color(feat):
    tw = feat.split(":")[0]
    return {"prot_t5_xl": INK, "esm2_650M": TEAL, "esm2_150M": GOLD, "esm2_35M": MIST,
            "ankh_base": TERRA, "esm2_3B": "#1C2B33"}.get(tw, SLATE)
cols_j = [tower_color(f) for f in names_j]
ax.barh(range(10), vals_j, color=cols_j, alpha=0.85, height=0.62, zorder=2)
ax.set_yticks(range(10)); ax.set_yticklabels(names_j, fontsize=7.0)
ax.set_xlabel("mean |SHAP| (VRC2)", fontsize=8.6)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "J", dx=-0.20)

save_fig(fig, "Fig7_interpretability")
print("Fig7 v3 done")

# FONTS_SCALED_135
