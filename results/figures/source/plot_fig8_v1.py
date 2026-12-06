# -*- coding: utf-8 -*-
"""Fig8 (4x4, near-square) - Biological discovery: within-segment DMS landscape
(M7), residue rules (M5), BLM necessity (M6), public-epitope overlap, sticky-
peptide readout. Panel A spans 2x2. All arrays recomputed from
results/peds_oof_preds.npz + published JSONs (asserted)."""
import os, sys, csv, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from matplotlib.colors import PowerNorm

set_style()
NEUT_C = "#C7D2D5"
VL = jload(R + "/interp/vrc2_l1_rules.json")
EL = jload(R + "/interp/E_l1_surrogate_rules.json")
Z = np.load(R + "/peds_oof_preds.npz", allow_pickle=True)
oof_grp = Z["oof_grouped"]; oof_dms = Z["oof_dms"]
seg_id = Z["seg_id"]; Yped = Z["Y"]
Bped = (Yped >= np.quantile(Yped, 0.80)).astype(int)
n_segs = len(np.unique(seg_id))

# per-segment DMS AUROC + rho (recompute, assert published)
from sklearn.metrics import roc_auc_score as _auc
seg_sizes = np.bincount(seg_id, minlength=n_segs)
big = np.where(seg_sizes >= 40)[0]
dms_aucs, dseg_rhos, big_used = [], [], []
for si in big:
    idx = np.where(seg_id == si)[0]
    if len(np.unique(Bped[idx])) < 2: continue
    dms_aucs.append(_auc(Bped[idx], oof_dms[idx]))
    dseg_rhos.append(spearmanr(Yped[idx], oof_dms[idx])[0])
    big_used.append(si)
dms_aucs = np.array(dms_aucs); dseg_rhos = np.array(dseg_rhos)
pub = jload(R + "/internal_grouped_fix.json")["within_segment_DMS"]
assert abs(float(np.median(dms_aucs)) - pub["median_AUROC"]) < 5e-3, np.median(dms_aucs)
assert len(dms_aucs) == pub["n_segments"]

# scans + codon-level effect (fused-MLP OOF = final internal model family)
scans = []
f = open(D + "/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    scans.append(parts[1] if len(parts) >= 3 else "NA")
scans = np.array(scans)
oof_eff = oof_dms  # published codon validation (internal_final_grouped.json) uses the within-segment DMS model
pred_eff, obs_eff, codon_pos = [], [], []
for si in big:
    idx = np.where(seg_id == si)[0]
    wt = idx[scans[idx] == "wildtype"]
    if len(wt) == 0: continue
    p_wt = oof_eff[wt[0]]; y_wt = Yped[wt[0]]
    for i in idx:
        sc = scans[i]
        if sc == "wildtype" or not sc.startswith("A"): continue
        try: codon = int(sc[1:])
        except: continue
        pred_eff.append(oof_eff[i] - p_wt); obs_eff.append(Yped[i] - y_wt)
        codon_pos.append(codon)
pred_eff = np.array(pred_eff); obs_eff = np.array(obs_eff); codon_pos = np.array(codon_pos)
codon_rho = spearmanr(pred_eff, obs_eff)[0]
pub_codon = jload(R + "/internal_final_grouped.json")["codon_validation_within_segment"]["spearman"]
assert abs(codon_rho - pub_codon) < 2e-3, (codon_rho, pub_codon)
print("codon rho = %.4f (published %.4f, n=%d)" % (codon_rho, pub_codon, len(pred_eff)), flush=True)

fig = plt.figure(figsize=(11.6, 12.3))
gs = fig.add_gridspec(4, 4, figure=fig, left=0.062, right=0.985, top=0.972, bottom=0.042,
                      wspace=0.50, hspace=0.62)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

# ---------- A (2x2): per-segment DMS landscape skill ----------
ax = axat(0, 2, 0, 2)
from scipy.stats import gaussian_kde
ax.axvline(0.5, color="#4A5B60", lw=0.9, ls="--", zorder=3)
ax.text(0.495, 0.80, "chance 0.5", fontsize=5.4, color="#5A6A70", rotation=90,
        va="top", ha="right")
med_v = float(np.median(dms_aucs))
ax.axvline(med_v, color=INK, lw=1.4, zorder=4)
kde = gaussian_kde(dms_aucs); kde.set_bandwidth(0.05)
grid = np.linspace(0.44, 1.02, 240)
dens = kde(grid); dens = dens / dens.max() * 0.30
BASE = 0.30
ax.fill_between(grid, BASE - dens, BASE, color=INK, alpha=0.40, lw=0, zorder=2)
ax.plot(grid, BASE - dens, color=INK, lw=0.9, zorder=3)
ax.scatter(dms_aucs, 0.72 + np.random.RandomState(1).uniform(-0.045, 0.045, len(dms_aucs)),
           s=8, color=INK, alpha=0.5, lw=0, zorder=4)
q1, q3 = np.quantile(dms_aucs, [0.25, 0.75])
ax.plot([q1, q1], [0.36, 0.44], color="#22343C", lw=1.0, zorder=4)
ax.plot([q3, q3], [0.36, 0.44], color="#22343C", lw=1.0, zorder=4)
ax.plot([q1, q3], [0.40, 0.40], color="#22343C", lw=2.0, zorder=4)
ax.plot([med_v, med_v], [0.375, 0.425], color="white", lw=1.8, zorder=5)
ax.text(med_v - 0.008, 0.06, "median %.3f (IQR %.2f-%.2f)" % (med_v, q1, q3),
        fontsize=6.4, color=INK, ha="right")
ax.set_ylim(0.0, 0.82)
ax.set_xlim(0.44, 1.02)
ax.set_yticks([])
ax.set_xlabel("Per-segment landscape AUROC (within-segment KFold, n=%d segments)" % len(dms_aucs))
panel_letter(ax, "A", dy=1.03)

# ---------- B: per-segment rho ECDF ----------
ax = axat(0, 1, 2, 3)
ecdf_plot(ax, [(dseg_rhos, dict(color=INK, lw=1.6, ls="-", zorder=5, label="per-segment rho"))], None)
med = np.median(dseg_rhos)
ax.axvline(med, color=GOLD, lw=1.1, ls="--", zorder=4)
ax.text(med + 0.02, 0.10, "median %.3f" % med, fontsize=5.6, color="#8A6D1F", rotation=90)
ax.axvline(0, color=MIST, lw=0.8, zorder=2)
legend_out(ax, y=0.99)
ax.set_xlabel("Per-segment Spearman rho (model vs observed Y)"); ax.set_ylabel("ECDF")
panel_letter(ax, "B")

# ---------- C: codon-level effect ----------
ax = axat(0, 1, 3, 4)
hb = ax.hexbin(pred_eff, obs_eff, gridsize=34, cmap=CMAP_SEQ, mincnt=1,
               linewidths=0.1, norm=PowerNorm(0.4))
lim = 0.55
ax.plot([-lim, lim], [-lim, lim], color=TERRA, lw=0.9, ls="--", zorder=3)
ax.text(0.03, 0.95, "rho = %.3f\nn = %d" % (codon_rho, len(pred_eff)), transform=ax.transAxes,
        fontsize=5.4, va="top", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C9D4D7", lw=0.5))
ax.set_xlabel("Predicted codon effect"); ax.set_ylabel("Observed codon effect")
ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
panel_letter(ax, "C")

# ---------- D: ISM residue removal ranked ----------
ax = axat(1, 2, 2, 3)
G = jload(R + "/interp/G_true_ism_650M_grouped.json")
rem = sorted(G["removing_ORIG_aa_lowers_pred_grouped"].items(), key=lambda kv: kv[1])
names_d = [k for k, _ in rem]; vals_d = [v for _, v in rem]
hot = {"K", "C", "R", "L", "I", "V"}
cols_d = [TERRA if k in hot else SLATE for k in names_d]
for i, (k, v) in enumerate(zip(names_d, vals_d)):
    ax.plot([0, v], [i, i], color=cols_d[i], lw=0.8, alpha=0.35, zorder=2)
    ax.scatter([v], [i], s=24, color=cols_d[i], zorder=5, ec="white", lw=0.5)
    if k in hot:
        ax.scatter([v], [i], s=64, fc="none", ec=GOLD, lw=1.1, zorder=6)
ax.set_yticks(range(len(names_d))); ax.set_yticklabels(names_d, fontsize=5.8)
ax.set_xlabel("drop in prediction when residue removed\n(grouped ISM, 650M channel, held-out %.3f)"
              % G["heldout_auroc_grouped_650M"], fontsize=6.0)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "D")

# ---------- E: W/M vs transferable contrast ----------
ax = axat(1, 2, 3, 4)
GR = jload(R + "/interp/G_true_ism_650M.json")
rem_key_gr = [k for k in GR if k.startswith("removing_ORIG")][0]
grp_keys = {"transferable K>C>R>L/I/V": ["K", "C", "R", "L", "I", "V"],
            "within-segment aromatic W/M": ["W", "M"]}
gv = {nm: np.mean([G["removing_ORIG_aa_lowers_pred_grouped"][a] for a in aa])
      for nm, aa in grp_keys.items()}
rem_vals_gr = GR[rem_key_gr]
gw = {}
for nm, aa in grp_keys.items():
    vals_ok = [rem_vals_gr[a] for a in aa if rem_vals_gr.get(a) is not None]
    assert vals_ok, "no row-level values for %s" % nm
    gw[nm] = float(np.mean(vals_ok))
x = np.arange(2)
for j, (nm, dct, c, mk) in enumerate([("grouped lens (transferable)", gv, INK, "o"),
                                      ("row-level lens (within-segment)", gw, TERRA, "s")]):
    vs = [dct[k] for k in grp_keys]
    ax.plot(x, vs, mk + "-", color=c, ms=6, lw=1.2, label=nm, alpha=0.9)
    for xi, v in zip(x, vs):
        ax.text(xi + (0.05 if j == 0 else -0.05), v, "%.4f" % v, fontsize=5.2,
                ha="left" if j == 0 else "right", va="bottom", color=c)
ax.set_xticks(x); ax.set_xticklabels(list(grp_keys.keys()), fontsize=5.8)
ax.set_ylabel("mean residue-removal effect")
ax.legend(fontsize=5.0, loc="upper right")
panel_letter(ax, "E")

# ---------- F: one-hot surrogate vs BLM-channel ----------
ax = axat(2, 3, 0, 1)
CI = jload(R + "/interp/C_ism_aa_preferences.json")
ctxs_f = [("VRC2", CI["VRC"]["surrogate_pearson_r"], VL["surrogate_AUROC_vs_model"], INK),
          ("MyImm", CI["MyImm"]["surrogate_pearson_r"], EL["MyImm"]["surrogate_AUROC_vs_model"], TERRA),
          ("hfc", CI["hfc"]["surrogate_pearson_r"], EL["hfc"]["surrogate_AUROC_vs_model"], TEAL)]
xf = np.arange(3)
ax.scatter(xf - 0.16, [abs(r) for _, r, _, _ in ctxs_f], s=40, color=MIST, zorder=5,
           ec="white", lw=0.6, label="one-hot AA surrogate |r|")
ax.scatter(xf + 0.16, [b for _, _, b, _ in ctxs_f], s=40, color=INK, zorder=5,
           ec="white", lw=0.6, label="BLM-channel surrogate AUROC")
for i, (nm, r, b, c) in enumerate(ctxs_f):
    ax.text(i - 0.16, abs(r) + 0.02, "%.2f" % abs(r), ha="center", fontsize=5.0, color="#8A9BA1")
    ax.text(i + 0.16, b + 0.02, "%.2f" % b, ha="center", fontsize=5.0, color=INK)
ax.axhline(0.5, color=MIST, lw=0.8, ls="--", zorder=1)
ax.text(2.45, 0.515, "AUROC chance", fontsize=4.8, color="#8A9BA1", ha="right")
ax.set_xticks(xf); ax.set_xticklabels([c[0] for c in ctxs_f], fontsize=6.0)
ax.set_ylim(0, 1.1); ax.set_ylabel("knowledge recovery")
ax.legend(fontsize=5.0, loc="center right", frameon=True, framealpha=0.9,
          facecolor="white", edgecolor="none")
panel_letter(ax, "F")

# ---------- G: genus composition + median prevalence ----------
ax = axat(2, 3, 1, 2)
dv = np.load(D + "/vrc2_immunoprev.npz", allow_pickle=True)
genus_all = np.array([str(g) for g in dv["genus"]])
import collections
cnt = collections.Counter(genus_all)
gen_names = ["Cytomegalovirus", "Lymphocryptovirus", "Enterovirus", "other"]
counts = [cnt.get("Cytomegalovirus", 0), cnt.get("Lymphocryptovirus", 0),
          cnt.get("Enterovirus", 0), sum(v for k, v in cnt.items() if k not in
          ("Cytomegalovirus", "Lymphocryptovirus", "Enterovirus"))]
ypos = np.arange(4)[::-1]
ax.barh(ypos, counts, color=[INK, TEAL, GOLD, MIST], height=0.6, zorder=2)
for y0, c0, g in zip(ypos, counts, gen_names):
    m = (genus_all == g) if g != "other" else ~np.isin(genus_all, gen_names[:3])
    ax.text(c0 + 60, y0, "n=%d | medY=%.3f" % (c0, float(np.median(dv["Y"][m]))),
            fontsize=5.2, va="center", color="#4A5B60")
ax.set_yticks(ypos); ax.set_yticklabels(gen_names, fontsize=5.8)
ax.set_xlabel("peptide count")
ax.set_xlim(0, 4600)
panel_letter(ax, "G")

# ---------- H: top-3 segment strips ----------
ax = axat(2, 3, 2, 3)
top3 = sorted(big_used, key=lambda s: -seg_sizes[s])[:3]
for j, si in enumerate(top3):
    idx = np.where(seg_id == si)[0]
    rho_s = spearmanr(Yped[idx], oof_dms[idx])[0]
    ax.scatter(Yped[idx] + (np.random.RandomState(j).rand(len(idx)) - 0.5) * 0.004,
               oof_dms[idx] + (j - 1) * 0.0,
               s=4, alpha=0.5, color=[INK, TEAL, TERRA][j], lw=0,
               label="seg %d (n=%d, rho=%.2f)" % (si, len(idx), rho_s))
ax.set_xlabel("Observed prevalence (jittered)")
ax.set_ylabel("Model score (within-segment OOF)")
ax.legend(fontsize=4.8, loc="lower left", bbox_to_anchor=(0.07, 1.02), ncol=1,
          frameon=True, framealpha=0.9, facecolor="white", edgecolor="none")
panel_letter(ax, "H")

# ---------- I: sticky-peptide readout ----------
ax = axat(2, 3, 3, 4)
seqs_v = [str(s) for s in dv["seqs"]]
rng_v = np.random.RandomState(42)
ti_v = None
_fi = rng_v.choice(len(seqs_v), int(0.2 * len(seqs_v)), replace=False)
ti_v = np.setdiff1d(np.arange(len(seqs_v)), _fi)
zv = np.load(R + "/preds/final_vrc2_preds.npz", allow_pickle=True)
assert len(ti_v) == len(zv["ens"])
fracs = []
for s in seqs_v:
    L = max(len(s), 1)
    arom = sum(1 for c in s if c in "FWY") / L
    hyd = sum(1 for c in s if c in "AILMFWV") / L
    fracs.append(arom + hyd)
fracs = np.array(fracs)[ti_v]
ens = zv["ens"]
ax.scatter(fracs, ens, s=3.5, alpha=0.25, color=INK, lw=0)
bin_e = np.quantile(fracs, np.linspace(0, 1, 13))
bxs, bys = [], []
for i in range(12):
    m = (fracs >= bin_e[i]) & (fracs < bin_e[i + 1])
    if m.sum() < 5: continue
    bxs.append(fracs[m].mean()); bys.append(ens[m].mean())
ax.plot(bxs, bys, "o-", color=TERRA, ms=3.4, lw=1.2, label="bin means")
rho_i = spearmanr(fracs, ens)[0]
ax.text(0.03, 0.95, "rho = %.2f" % rho_i, transform=ax.transAxes, fontsize=5.6, va="top",
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C9D4D7", lw=0.5))
ax.set_xlabel("aromatic + hydrophobic fraction")
ax.set_ylabel("EpiPrev score (VRC2)")
ax.legend(fontsize=5.0, loc="upper right")
panel_letter(ax, "I")

# ---------- J: segment size vs DMS AUROC ----------
ax = axat(3, 4, 0, 1)
sizes = [seg_sizes[s] for s in big_used]
ax.scatter(sizes, dms_aucs, s=16, c=dseg_rhos, cmap=CMAP_SEQ, lw=0.3, ec="white")
cb = fig.colorbar(ax.collections[0], ax=ax, pad=0.02, aspect=20)
cb.set_label("per-seg rho", fontsize=5.0); cb.ax.tick_params(labelsize=4.8)
ax.axhline(0.5, color=MIST, lw=0.8, ls="--", zorder=1)
ax.set_xlabel("segment size (variants)"); ax.set_ylabel("per-segment AUROC")
ax.set_xscale("log")
ax.set_xticks([60, 100, 200, 400])
ax.set_xticklabels(["60", "100", "200", "400"], fontsize=5.4)
ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
panel_letter(ax, "J")

# ---------- K: codon-position effect profile ----------
ax = axat(3, 4, 1, 2)
pos_arr = np.array(codon_pos)
abse = np.abs(pred_eff)
meds, p95s = [], []
for p in range(0, 54, 3):
    m = (pos_arr >= p) & (pos_arr < p + 3)
    if m.sum() < 30: continue
    meds.append(np.median(abse[m])); p95s.append(np.percentile(abse[m], 95))
ax.plot(np.arange(0, 54, 3)[:len(meds)], meds, "o-", color=INK, ms=3, lw=1.1, label="median |effect|")
ax.plot(np.arange(0, 54, 3)[:len(p95s)], p95s, "o-", color=GOLD, ms=2.6, lw=0.9, label="P95 |effect|")
ax.set_xlabel("scan codon position (3-codon window start)")
ax.set_ylabel("|predicted effect|")
ax.legend(fontsize=5.0, loc="upper right")
panel_letter(ax, "K")

# ---------- L: per-genus calibration ----------
ax = axat(3, 4, 2, 3)
zv2 = np.load(R + "/preds/final_vrc2_preds.npz", allow_pickle=True)
bb = zv2["b"].astype(int)
for gname, k in [("Cytomegalovirus", "CMV"), ("Lymphocryptovirus", "EBV"), ("Enterovirus", "Entero")]:
    msk = zv2["genus"] == gname
    calib(ax, bb[msk], zv2["ens"][msk], MODEL_STYLE[k], n=8, ms=2.2)
legend_out(ax, y=0.99)
ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed fraction")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
panel_letter(ax, "L")

# ---------- M: public-epitope score shift ----------
ax = axat(3, 4, 3, 4)
ov = zv2["overlap"].astype(bool)
bp = ax.boxplot([zv2["ens"][ov], zv2["ens"][~ov]], positions=[0, 1], widths=0.5,
                showfliers=False, patch_artist=True, medianprops=dict(color="white", lw=1.4))
for patch, c in zip(bp["boxes"], [INK, NEUT_C]):
    patch.set_facecolor(c); patch.set_edgecolor("#4A5B60"); patch.set_alpha(0.85)
for whisk in bp["whiskers"]: whisk.set_color("#4A5B60"); whisk.set_lw(0.7)
for cap in bp["caps"]: cap.set_color("#4A5B60"); cap.set_lw(0.7)
for j, m0 in enumerate([ov, ~ov]):
    idx = np.where(m0)[0]
    jit = np.random.RandomState(j).uniform(-0.13, 0.13, len(idx)) + j
    ax.scatter(jit, zv2["ens"][idx], s=3.5, alpha=0.4, color=[INK, "#9FB0B5"][j], lw=0, zorder=3)
ax.set_xticks([0, 1])
ax.set_xticklabels(["PEDS wildtype\nmatches (n=%d)" % ov.sum(), "other VRC2\n(n=%d)" % (~ov).sum()],
                   fontsize=5.2)
ax.set_ylabel("EpiPrev score")
mw_u = float(np.median(zv2["ens"][ov]) - np.median(zv2["ens"][~ov]))
ax.text(0.03, 0.96, "median shift %+.3f" % mw_u, transform=ax.transAxes, fontsize=5.2, va="top")
panel_letter(ax, "M")

save_fig(fig, "Fig8_discovery")
print("Fig8 done")
