# -*- coding: utf-8 -*-
"""Fig8 v3 (5x5) - Biological discovery, model = EpiCENSUS.
A DMS composite 3x3 | B rho ECDF 1x2, C codon hexbin 1x2 | D ISM dot 1x2,
E W/M contrast, F codon-position band 1x2 | G size-AUROC bubble 1x2,
H rank-rank hero segment, I genus bubble, J public-epitope ridge |
K sticky bubble 1x3, L genus calibration 1x2."""
import os, sys, csv, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v4common import *
from matplotlib.colors import PowerNorm
from matplotlib.patches import Patch

set_style()
VL = jload(R + "/interp/vrc2_l1_rules.json")
EL = jload(R + "/interp/E_l1_surrogate_rules.json")
Z = np.load(R + "/peds_oof_preds.npz", allow_pickle=True)
oof_grp = Z["oof_grouped"]; oof_dms = Z["oof_dms"]
seg_id = Z["seg_id"]; Yped = Z["Y"]
Bped = (Yped >= np.quantile(Yped, 0.80)).astype(int)
n_segs = len(np.unique(seg_id))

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
assert abs(float(np.median(dms_aucs)) - pub["median_AUROC"]) < 5e-3
assert len(dms_aucs) == pub["n_segments"]

scans = []
f = open(D + "/raw/hfc_pubEpitopes.csv", encoding="utf-8", errors="replace")
r = csv.reader(f); next(r)
for row in r:
    parts = row[0].split("_")
    scans.append(parts[1] if len(parts) >= 3 else "NA")
scans = np.array(scans)
oof_eff = oof_dms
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
assert abs(codon_rho - pub_codon) < 2e-3

fig = plt.figure(figsize=(13.6, 14.5))
gs = fig.add_gridspec(5, 5, figure=fig, left=0.058, right=0.988, top=0.978, bottom=0.034,
                      wspace=0.50, hspace=0.58)

def axat(r0, r1, c0, c1):
    return fig.add_subplot(gs[r0:r1, c0:c1])

# ---------- A (3x3): DMS composite hero ----------
ax = axat(0, 3, 0, 3)
from scipy.stats import gaussian_kde
ax.axvline(0.5, color="#4A5B60", lw=0.9, ls="--", zorder=3)
ax.text(0.495, 0.80, "chance 0.5", fontsize=8.1, color="#5A6A70", rotation=90,
        va="top", ha="right")
med_v = float(np.median(dms_aucs))
kde = gaussian_kde(dms_aucs); kde.set_bandwidth(0.032)
grid = np.linspace(0.44, 1.02, 240)
dens = kde(grid); dens = dens / dens.max() * 0.28
BASE = 0.30
ax.fill_between(grid, BASE - dens, BASE, color=INK, alpha=0.40, lw=0, zorder=2)
ax.plot(grid, BASE - dens, color=INK, lw=0.9, zorder=3)
ax.scatter(dms_aucs, 0.72 + np.random.RandomState(1).uniform(-0.045, 0.045, len(dms_aucs)),
           s=10, color=INK, alpha=0.5, lw=0, zorder=4)
q1, q3 = np.quantile(dms_aucs, [0.25, 0.75])
ax.plot([q1, q1], [0.355, 0.425], color="#22343C", lw=1.0, zorder=4)
ax.plot([q3, q3], [0.355, 0.425], color="#22343C", lw=1.0, zorder=4)
ax.plot([q1, q3], [0.39, 0.39], color="#22343C", lw=2.2, zorder=4)
ax.plot([med_v, med_v], [0.372, 0.408], color="white", lw=1.8, zorder=5)
ax.plot([med_v, med_v], [0.02, BASE - dens.max() * 0.02], color=INK, lw=1.2, zorder=4)
ax.text(med_v - 0.008, 0.045, "median %.3f (IQR %.2f-%.2f)" % (med_v, q1, q3),
        fontsize=9.2, color=INK, ha="right")
ax.set_ylim(0.0, 0.82); ax.set_xlim(0.44, 1.02); ax.set_yticks([])
ax.set_xlabel("Per-segment landscape AUROC (n=%d segments)" % len(dms_aucs))
panel_letter(ax, "A", dx=-0.045)

# ---------- B (1x2): per-segment rho ECDF ----------
ax = axat(0, 1, 3, 5)
ecdf_plot(ax, [(dseg_rhos, dict(color=INK, lw=1.7, ls="-", zorder=5, label="per-seg rho"))], None)
med = np.median(dseg_rhos)
ax.axvline(med, color=GOLD, lw=1.2, ls="--", zorder=4)
ax.text(med + 0.02, 0.10, "median %.3f" % med, fontsize=7.8, color="#8A6D1F", rotation=90)
ax.axvline(0, color=MIST, lw=0.8, zorder=2)
legend_out(ax, y=0.99)
ax.set_xlabel("Per-segment Spearman rho"); ax.set_ylabel("ECDF")
panel_letter(ax, "B", dx=-0.075)

# ---------- C (1x2): codon hexbin ----------
ax = axat(1, 2, 3, 5)
hb = ax.hexbin(pred_eff, obs_eff, gridsize=34, cmap=CMAP_SEQ, mincnt=1,
               linewidths=0.1, norm=PowerNorm(0.4))
lim = 0.55
ax.plot([-lim, lim], [-lim, lim], color=TERRA, lw=0.9, ls="--", zorder=3)
ax.text(0.03, 0.95, "rho = %.3f (n=%d)" % (codon_rho, len(pred_eff)), transform=ax.transAxes,
        fontsize=7.8, va="top", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C9D4D7", lw=0.5))
ax.set_xlabel("Predicted codon effect"); ax.set_ylabel("Observed codon effect")
ax.set_xlim(-lim, lim); ax.set_ylim(-lim, lim)
panel_letter(ax, "C", dx=-0.075)

# ---------- D (1x2): ISM residue ranked dot ----------
ax = axat(2, 3, 3, 5)
G = jload(R + "/interp/G_true_ism_650M_grouped.json")
rem = sorted(G["removing_ORIG_aa_lowers_pred_grouped"].items(), key=lambda kv: kv[1])
names_d = [k for k, _ in rem]; vals_d = [v for _, v in rem]
hot = {"K", "C", "R", "L", "I", "V"}
cols_d = [TERRA if k in hot else SLATE for k in names_d]
for i, (k, v) in enumerate(zip(names_d, vals_d)):
    ax.plot([0, v], [i, i], color=cols_d[i], lw=0.8, alpha=0.35, zorder=2)
    ax.scatter([v], [i], s=26, color=cols_d[i], zorder=5, ec="white", lw=0.5)
    if k in hot:
        ax.scatter([v], [i], s=70, fc="none", ec=GOLD, lw=1.1, zorder=6)
ax.set_yticks(range(len(names_d))); ax.set_yticklabels(names_d, fontsize=8.1)
ax.set_xlabel("drop when residue removed (ISM, held-out %.3f)"
              % G["heldout_auroc_grouped_650M"], fontsize=8.4)
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "D", dx=-0.075)

# ---------- E: W/M vs transferable ----------
ax = axat(3, 4, 0, 1)
GR = jload(R + "/interp/G_true_ism_650M.json")
rem_key_gr = [k for k in GR if k.startswith("removing_ORIG")][0]
grp_keys = {"transferable\nK>C>R>L/I/V": ["K", "C", "R", "L", "I", "V"],
            "aromatic\nW/M": ["W", "M"]}
rem_vals_gr = GR[rem_key_gr]
gv = {}; gw = {}
for nm, aa in grp_keys.items():
    gv[nm] = float(np.mean([G["removing_ORIG_aa_lowers_pred_grouped"][a] for a in aa]))
    vals_ok = [rem_vals_gr[a] for a in aa if rem_vals_gr.get(a) is not None]
    gw[nm] = float(np.mean(vals_ok))
x = np.arange(2)
for j, (nm, dct, c, mk) in enumerate([("grouped", gv, INK, "o"),
                                      ("row-level", gw, TERRA, "s")]):
    vs = [dct[k] for k in grp_keys]
    ax.plot(x, vs, mk + "-", color=c, ms=6, lw=1.2, label=nm, alpha=0.9)
    for xi, v in zip(x, vs):
        if j == 0:
            ax.text(xi + 0.06, v, "%.4f" % v, fontsize=6.8, ha="left", va="bottom", color=c)
        else:
            ax.text(xi + 0.06, v - 0.0006, "%.4f" % v, fontsize=6.8, ha="left", va="top", color=c)
ax.set_xticks(x); ax.set_xticklabels(list(grp_keys.keys()), fontsize=7.6)
ax.set_ylabel("mean removal effect")
ax.legend(fontsize=7.0, loc="upper right")
panel_letter(ax, "E", dx=-0.19)

# ---------- F: codon-position band (1x2) ----------
ax = axat(3, 4, 1, 2)
pos_arr = np.array(codon_pos)
abse = np.abs(pred_eff)
meds, p05s, p95s = [], [], []
xs_f = []
for p in range(0, 54, 3):
    m0 = (pos_arr >= p) & (pos_arr < p + 3)
    if m0.sum() < 30: continue
    xs_f.append(p + 1)
    meds.append(np.median(abse[m0]))
    p05s.append(np.percentile(abse[m0], 5))
    p95s.append(np.percentile(abse[m0], 90))
ax.fill_between(xs_f, p05s, p95s, color=PALE_INK, zorder=1, label="P5-P90")
ax.plot(xs_f, meds, "o-", color=INK, ms=3.4, lw=1.3, label="median")
ax.set_xlabel("scan codon position (window start)")
ax.set_ylabel("|predicted effect|")
ax.legend(fontsize=7.3, loc="upper right")
panel_letter(ax, "F", dx=-0.075)

# ---------- G (1x2): size vs AUROC bubble ----------
ax = axat(3, 4, 2, 4)
sizes = [seg_sizes[s] for s in big_used]
sc = ax.scatter(sizes, dms_aucs, s=26, c=dseg_rhos, cmap=CMAP_SEQ, lw=0.3, ec="white")
cb = fig.colorbar(sc, ax=ax, pad=0.015, aspect=24)
cb.set_label("per-seg rho", fontsize=7.3); cb.ax.tick_params(labelsize=6.8)
ax.axhline(0.5, color=MIST, lw=0.8, ls="--", zorder=1)
ax.set_xlabel("segment size (variants)"); ax.set_ylabel("per-segment AUROC")
ax.set_xscale("log")
ax.set_xticks([60, 100, 200, 400])
ax.set_xticklabels(["60", "100", "200", "400"], fontsize=7.8)
ax.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
panel_letter(ax, "G", dx=-0.075)

# ---------- H: rank-rank hero segment ----------
ax = axat(3, 4, 4, 5)
si = sorted(big_used, key=lambda s: -seg_sizes[s])[0]
idx = np.where(seg_id == si)[0]
yo = Yped[idx]; pm = oof_dms[idx]
ro = np.argsort(np.argsort(-yo)); rm = np.argsort(np.argsort(-pm))
ax.scatter(ro, rm, s=9, color=INK, alpha=0.55, lw=0, zorder=4)
ax.plot([0, len(idx)], [0, len(idx)], color=MIST, lw=0.8, ls="--", zorder=2)
rho_h = spearmanr(yo, pm)[0]
ax.text(0.03, 0.95, "seg %d (n=%d)\nrho = %.2f" % (si, len(idx), rho_h), transform=ax.transAxes,
        fontsize=7.6, va="top", bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C9D4D7", lw=0.5))
ax.set_xlabel("rank by observed Y"); ax.set_ylabel("rank by model"); ax.set_xticks([0, 50, 100]); ax.set_yticks([0, 50, 100])
panel_letter(ax, "H", dx=-0.19)

# ---------- I: genus composition bubble ----------
ax = axat(4, 5, 0, 1)
dv = np.load(D + "/vrc2_immunoprev.npz", allow_pickle=True)
genus_all = np.array([str(g) for g in dv["genus"]])
gen_names = ["CMV", "EBV", "Ent", "other"]
raw_names = ["Cytomegalovirus", "Lymphocryptovirus", "Enterovirus"]
counts = [int((genus_all == g).sum()) for g in raw_names]
counts.append(int((~np.isin(genus_all, raw_names)).sum()))
ypos = np.arange(4)[::-1]
for y0, c0, ccol in zip(ypos, counts, [INK, TEAL, GOLD, MIST]):
    t = c0 / 4600.0
    ax.scatter([c0 / 2], [y0], s=120 + t * 700, color=ccol, alpha=0.85, zorder=3, ec="white", lw=0.7)
    ax.text(c0 / 2, y0, "%d" % c0, ha="center", va="center", fontsize=7.3,
            color=adapt_text(ccol if t > 0.25 else "#FFFFFF") if t > 0.25 else "#22343C", zorder=4)
ax.set_yticks(ypos); ax.set_yticklabels(gen_names, fontsize=8.4)
ax.set_xlim(-300, 4600); ax.set_ylim(-0.6, 3.6)
ax.set_xlabel("peptide count (bubble size = n)")
ax.grid(axis="x", lw=0.3); ax.grid(axis="y", lw=0)
panel_letter(ax, "I", dx=-0.20)

# ---------- J: public-epitope ridgeline (1 cell) ----------
ax = axat(4, 5, 1, 2)
zv2 = np.load(R + "/preds/final_vrc2_preds.npz", allow_pickle=True)
ov = zv2["overlap"].astype(bool)
NEUT = "#AEBDC2"
def ridge(ax, vals, x0, color, h=0.40, abw=0.035):
    kd = gaussian_kde(vals); kd.set_bandwidth(abw)
    gx = np.linspace(-0.05, 1.05, 300)
    dn = kd(gx); dn = dn / dn.max() * h
    ax.fill_between(gx, x0, x0 + dn, color=color, alpha=0.55, lw=0.8, zorder=3)
    ax.plot(gx, x0 + dn, color=color, lw=1.0, zorder=4)
    med = np.median(vals)
    ax.plot([med, med], [x0 + 0.02, x0 + h * 0.72], color="#22343C", lw=1.6, zorder=5)
ridge(ax, zv2["ens"][ov], 0.45, INK, abw=0.055)
ridge(ax, zv2["ens"][~ov], 0.0, NEUT, abw=0.035)
ax.text(0.30, 0.90, "PEDS WT (n=%d)" % ov.sum(), fontsize=7.6, color=INK)
ax.text(0.02, 0.47, "other (n=%d)" % (~ov).sum(), fontsize=7.6, color="#5A6A70")
mw_u = float(np.median(zv2["ens"][ov]) - np.median(zv2["ens"][~ov]))
chip(ax, 0.55, 0.28, "shift %+.3f" % mw_u, color=TEAL, fs=5.6)
ax.set_xlabel("EpiCENSUS score")
ax.set_yticks([])
ax.set_xlim(-0.05, 1.05); ax.set_ylim(-0.08, 1.0)
panel_letter(ax, "J", dx=-0.19)

# ---------- K (1x2): sticky-peptide bubble ----------
ax = axat(4, 5, 2, 4)
seqs_v = [str(s) for s in dv["seqs"]]
rng_v = np.random.RandomState(42)
_fi = rng_v.choice(len(seqs_v), int(0.2 * len(seqs_v)), replace=False)
ti_v = np.setdiff1d(np.arange(len(seqs_v)), _fi)
fracs = []
for s in seqs_v:
    L = max(len(s), 1)
    fracs.append(sum(1 for c in s if c in "FWY") / L + sum(1 for c in s if c in "AILMFWV") / L)
fracs = np.array(fracs)[ti_v]
ens = zv2["ens"]
ax.scatter(fracs, ens, s=4, alpha=0.22, color=INK, lw=0)
bin_e = np.quantile(fracs, np.linspace(0, 1, 13))
bxs, bys = [], []
for i in range(12):
    m0 = (fracs >= bin_e[i]) & (fracs < bin_e[i + 1])
    if m0.sum() < 5: continue
    bxs.append(fracs[m0].mean()); bys.append(ens[m0].mean())
ax.plot(bxs, bys, "o-", color=TERRA, ms=4, lw=1.3, label="bin means")
rho_i = spearmanr(fracs, ens)[0]
ax.text(0.03, 0.95, "rho = %.2f" % rho_i, transform=ax.transAxes, fontsize=8.1, va="top",
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#C9D4D7", lw=0.5))
ax.set_xlabel("aromatic + hydrophobic fraction")
ax.set_ylabel("EpiCENSUS score (VRC2)")
ax.legend(fontsize=7.3, loc="upper right")
panel_letter(ax, "K", dx=-0.045)

# ---------- L (1 cell): genus calibration ----------
ax = axat(4, 5, 4, 5)
bb = zv2["b"].astype(int)
for gname, k in [("Cytomegalovirus", "CMV"), ("Lymphocryptovirus", "EBV"), ("Enterovirus", "Ent")]:
    msk = zv2["genus"] == gname
    calib(ax, bb[msk], zv2["ens"][msk], MODEL_STYLE[k], n=8, ms=2.4)
legend_out(ax, y=0.99)
ax.set_xlabel("Predicted probability"); ax.set_ylabel("Observed fraction")
ax.set_xlim(-0.02, 1.02); ax.set_ylim(-0.02, 1.02)
panel_letter(ax, "L", dx=-0.075)

save_fig(fig, "Fig8_discovery")
print("Fig8 v3 done")

# FONTS_SCALED_135
