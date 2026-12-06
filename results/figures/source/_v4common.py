# -*- coding: utf-8 -*-
"""EpiPrev figure common: palette, style, data loaders, drawing helpers.
All numbers loaded from real result files (rule 028). Palette: coolors muted-five
derivative (INK/TEAL/GOLD/ORANGE/TERRA), locked semantics across all figures."""
import os, json
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from scipy.stats import spearmanr
from sklearn.metrics import (roc_curve, precision_recall_curve, average_precision_score,
                             roc_auc_score)

R = r"C:/EpiPrev/results"
D = r"C:/EpiPrev/data"
FIG = r"C:/EpiPrev/results/figures"
OUT = os.path.join(FIG, "output")

# ---------------- palette (locked) ----------------
INK    = "#264653"   # OURS everywhere
TEAL   = "#2A9D8F"   # positive gain / clean subset
GOLD   = "#E9C46A"   # highlight ring / BP3
ORANGE = "#F4A261"   # Dolphyn-RF / MHCFlurry
TERRA  = "#E76F51"   # RF-family rivals / negative
SLATE  = "#7D8B91"   # other classical baselines
MIST   = "#B9C4C7"   # reference lines / chance
PALE_INK   = "#E9F0F0"
PALE_TEAL  = "#E7F4F1"
PALE_GOLD  = "#FCF4DE"
PALE_ORANGE= "#FDEEDF"
PALE_TERRA = "#FBE4DC"
SEQ = ["#EDF3F3", "#BFD6D6", "#8FBDBB", "#5FA39F", "#35857F", "#264653"]
CMAP_SEQ = LinearSegmentedColormap.from_list("ep_ink", SEQ)
CMAP_DIV = LinearSegmentedColormap.from_list("ep_div", [TERRA, "#FFFFFF", TEAL])
CMAP_WARM = LinearSegmentedColormap.from_list("ep_warm", [PALE_GOLD, GOLD, ORANGE, TERRA])

MODEL_STYLE = {   # semantics locked across all figures
    "OURS":    dict(color=INK,   lw=1.9, ls="-",  zorder=6, label="EpiCENSUS"),
    "OURS_ALT":dict(color=INK,   lw=1.2, ls="--", zorder=5, label="EpiCENSUS variant"),
    "blend":   dict(color=INK,   lw=1.9, ls="-",  zorder=6, label="EpiCENSUS (hybrid)"),
    "mlp":     dict(color=INK,   lw=1.2, ls="--", zorder=5, label="fused-MLP only"),
    "blm":     dict(color=SLATE, lw=1.2, ls=":",  zorder=4, label="BLM-6T"),
    "DolphynRF": dict(color=TERRA, lw=1.5, ls="--", zorder=5, label="D-RF"),
    "RF":      dict(color=TERRA, lw=1.5, ls="-",  zorder=5, label="RandomForest"),
    "HGB":     dict(color=SLATE, lw=1.3, ls="-.", zorder=4, label="HGB"),
    "LogReg":  dict(color=SLATE, lw=1.1, ls=":",  zorder=3, label="LogReg"),
    "Ridge":   dict(color=SLATE, lw=1.1, ls=(0,(1,1)), zorder=3, label="Ridge"),
    "BP3":     dict(color=GOLD,  lw=1.4, ls="-",  zorder=4, label="BP3"),
    "MHF":     dict(color=ORANGE, lw=1.4, ls="-", zorder=4, label="MHF"),
    "CMV":     dict(color=INK,  lw=1.5, ls="-", zorder=5, label="CMV"),
    "EBV":     dict(color=TEAL, lw=1.5, ls="-", zorder=5, label="EBV"),
    "Ent":  dict(color=GOLD, lw=1.5, ls="-", zorder=5, label="Ent"),
    "FULL":    dict(color=MIST, lw=1.1, ls="--", zorder=3, label="All peptides"),
}

# ---------------- global style ----------------
def pkw(style):
    """filter style dict to plot kwargs (z -> zorder)."""
    return {("zorder" if k == "z" else k): v for k, v in style.items()
            if k in ("color", "lw", "ls", "zorder", "z")}


def set_style():
    plt.rcParams.update({
        "font.family": "Arial", "font.size": 9.7,
        "axes.titlesize": 10.3, "axes.labelsize": 9.7,
        "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
        "legend.fontsize": 8.0, "figure.dpi": 150,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.2, "ytick.major.size": 2.2,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.linewidth": 0.3, "grid.color": "#DCE3E4", "grid.alpha": 0.8,
        "legend.frameon": False, "svg.fonttype": "none", "pdf.fonttype": 42,
        "axes.axisbelow": True,
    })

def panel_letter(ax, s, dx=-0.02, dy=1.04):
    ax.text(dx, dy, s, transform=ax.transAxes, fontsize=14.2, fontweight="bold",
            color="#1C2B33", ha="left", va="bottom")

def legend_out(ax, ncol=1, y=1.02, x0=0.055):
    hs, ls = ax.get_legend_handles_labels()
    if hs:
        ax.legend(bbox_to_anchor=(x0, y, 1, 0.12), loc="lower left",
                  ncol=ncol, handlelength=1.6, columnspacing=1.0, borderaxespad=0)

def adapt_text(hexbg, thresh=0.55):
    r, g, b = to_rgb(hexbg)
    return "white" if (0.299*r + 0.587*g + 0.114*b) < thresh else "#22343C"

def brk_marks(ax, xs=None, ys=None, w=1.6):
    """double-slash break marks at axis ends (axes-fraction space)."""
    if xs:
        trans = ax.get_xaxis_transform()
        for xx in xs:
            ax.plot([xx-w/2, xx+w/2], [-0.8, 0.8], color="#22343C", lw=0.9,
                    transform=trans, clip_on=False, zorder=9)
    if ys:
        trans = ax.get_yaxis_transform()
        for yy in ys:
            ax.plot([-0.8, 0.8], [yy-w/2, yy+w/2], color="#22343C", lw=0.9,
                    transform=trans, clip_on=False, zorder=9)

def break_gutter(ax, fx, w=0.016):
    """vertical double-slash gutter inside the axes at axes-fraction x=fx."""
    ax.axvspan(fx - w, fx + w, color="white", lw=0, zorder=6)
    for dx in (-w * 0.55, w * 0.55):
        ax.plot([fx + dx - w * 0.5, fx + dx + w * 0.5], [-0.02, 1.02],
                transform=ax.transAxes, color="#22343C", lw=0.9,
                clip_on=False, zorder=7)

def hero_band(ax, y0, y1, axis="y", color=PALE_GOLD, alpha=0.55):
    if axis == "y": ax.axhspan(y0, y1, color=color, alpha=alpha, zorder=0)
    else: ax.axvspan(y0, y1, color=color, alpha=alpha, zorder=0)

def chip(ax, x, y, txt, color=TEAL, fs=5.9):
    ax.annotate(txt, (x, y), fontsize=fs, color="white", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.22", fc=color, ec="none"), zorder=10)

# ---------------- data loaders (all real) ----------------
def jload(p):
    with open(p, encoding="utf-8") as f: return json.load(f)

def load_internal():
    z = np.load(R + "/preds/internal_grouped_oof.npz")
    d = np.load(D + "/hfc_immunoprev_train.npz", allow_pickle=False)
    Y = d["Y"].astype(np.float32)
    B = (Y >= np.quantile(Y, 0.80)).astype(int)
    blend = np.load(R + "/preds/internal_final_blend_oof.npz")["oof_blend"]
    mlp = np.load(R + "/preds/internal_final_oof.npz")["oof_mlp"]
    bp3 = np.load(R + "/preds/bp3_scores.npz")["hfc"]
    mhf = np.load(R + "/preds/mhcflurry_scores.npz")["hfc"]
    return dict(y=Y, b=B, blend=blend, mlp=mlp, blm=z["oof_blm"], hgb=z["oof_hgb"],
                drf=z["oof_drf"], bp3=bp3, mhf=mhf)

def load_vrc2():
    z = np.load(R + "/preds/final_vrc2_preds.npz", allow_pickle=True)
    bz = np.load(R + "/preds/vrc2_baseline_preds.npz")
    mz = np.load(R + "/preds/mhcflurry_vrc2_scores.npz")
    return dict(y=z["y"], b=z["b"].astype(int), ens=z["ens"], genus=z["genus"],
                overlap=z["overlap"].astype(bool),
                rf=bz["RandomForest"], hgb=bz["HistGradBoost"],
                lgr=bz["LogReg_L2"], ridge=bz["Ridge"], bp3=bz["BP3"],
                mhf=mz["scores"][mz["ti"]])

_BZ = {}
def bz_ridx(_=None):
    """myimm_baseline_preds rows correspond to ti_m = setdiff(arange(15000), fi_m)."""
    if "ti_m" not in _BZ:
        rng = np.random.RandomState(42)
        n_v = np.load(D + "/vrc2_immunoprev.npz", allow_pickle=True)["Y"].shape[0]
        _ = rng.choice(n_v, int(0.2*n_v), replace=False)
        fi_m = rng.choice(15000, int(0.2*15000), replace=False)
        _BZ["ti_m"] = np.setdiff1d(np.arange(15000), fi_m)
    return _BZ["ti_m"]

def load_myimm():
    z = np.load(R + "/preds/final_p3_preds_myimm.npz")
    bz = np.load(R + "/preds/myimm_baseline_preds.npz")
    ti = bz_ridx()
    bp3 = np.load(R + "/preds/bp3_scores.npz")["myimm"][ti]
    mhf = np.load(R + "/preds/mhcflurry_scores.npz")["myimm"][ti]
    ens = z["ens"].astype(np.float64)
    if ens.min() < 0 or ens.max() > 1:  # stored as logits -> sigmoid
        ens = 1.0 / (1.0 + np.exp(-ens))
    assert ens.min() >= 0 and ens.max() <= 1
    for nm, p, ref in [("BP3", bp3, 0.344), ("MHF", mhf, 0.579), ("OURS", ens, 0.8597)]:
        a = roc_auc_score(z["b"].astype(int), p)
        assert abs(a - ref) < 0.02, "myimm %s drifted: %.4f vs %.4f" % (nm, a, ref)
    return dict(y=z["y"], b=z["b"].astype(int), ens=ens.astype(np.float32),
                rf=bz["RandomForest"], hgb=bz["HistGradBoost"],
                lgr=bz["LogReg_L2"], ridge=bz["Ridge"], bp3=bp3, mhf=mhf)

# ---------------- curve helpers ----------------
def roc(ax, b, p, style, auc=None, show_auc=True, auc_fs=5.6, auc_dx=0.0, auc_dy=0.0):
    fpr, tpr, _ = roc_curve(b, p)
    a = float(roc_auc_score(b, p)) if auc is None else auc
    # Very light area fill stays behind every line, marker, and annotation.
    ax.fill_between(fpr, 0, tpr, color=style.get("color", INK), alpha=0.018, zorder=0)
    kw = pkw(style); kw["zorder"] = 15
    ax.plot(fpr, tpr, **kw)
    if show_auc:
        label_color = {GOLD: "#765D08", ORANGE: "#87421D", SLATE: "#3F4D53"}.get(style.get("color"), style.get("color", INK))
        ax.text(0.975 + auc_dx, 0.02 + auc_dy, "%s %.3f" % (style["label"], a),
                transform=ax.transAxes, ha="right", va="bottom", fontsize=max(auc_fs, 10.5),
                color=label_color, zorder=30,
                bbox=dict(boxstyle="round,pad=0.18", fc="white", ec="none", alpha=0.92))
    return a

def pr(ax, b, p, style, ap=None, show_ap=True):
    prc, rec, _ = precision_recall_curve(b, p)
    ap = average_precision_score(b, p) if ap is None else ap
    st = pkw(style)
    if style.get("label"): st["label"] = style["label"]
    ax.fill_between(rec, 0, prc, color=style.get("color", INK), alpha=0.012, zorder=0)
    st["zorder"] = 12
    ax.plot(rec, prc, **st)
    return ap

def calib(ax, b, p, style, n=10, marker="o", ms=2.6):
    q = np.quantile(p, np.linspace(0, 1, n+1)); q[0] -= 1e-9; q[-1] += 1e-9
    xs, ys = [], []
    for i in range(n):
        m = (p >= q[i]) & (p < q[i+1])
        if m.sum() < 3: continue
        xs.append(p[m].mean()); ys.append(b[m].mean())
    ax.plot([0, 1], [0, 1], color=MIST, lw=0.6, ls="--", zorder=1)
    # Calibration uncertainty is represented by a light point halo, not invented bands.
    ln = pkw(style)
    if style.get("label"): ln["label"] = style["label"]
    ax.plot(xs, ys, marker=marker, ms=ms, mec="white", mew=0.4, **ln)
    return xs, ys

def ef_curve(b, y, p, ks=np.linspace(0.02, 0.30, 15)):
    th_y = np.quantile(y, 0.90); ytop = (y >= th_y).astype(int)
    order = np.argsort(-p); out = []
    base = max(ytop.mean(), 1e-9)
    for k in ks:
        kk = max(int(len(y)*k), 1)
        out.append(ytop[order[:kk]].mean()/base)
    return ks, np.array(out)

def decile_capture(y, p, n=10):
    q = np.quantile(p, np.linspace(0, 1, n+1)); q[0] -= 1e-9; q[-1] += 1e-9
    xs, ys, lo, hi = [], [], [], []
    for i in range(n):
        m = (p >= q[i]) & (p < q[i+1])
        v = y[m]; mu = v.mean()
        se = v.std()/max(np.sqrt(len(v)), 1e-9)
        xs.append(i+0.5); ys.append(mu); lo.append(mu-1.96*se); hi.append(mu+1.96*se)
    return np.array(xs), np.array(ys), np.array(lo), np.array(hi)

def raincloud(ax, groups, colors, positions, widths=0.34, seed=0, kde_bw=0.06):
    """groups: list of sample arrays. half-violin(kde, peak-normalized) + box + jitter."""
    from scipy.stats import gaussian_kde
    rng = np.random.RandomState(seed)
    for vals, c, x0 in zip(groups, colors, positions):
        kde = gaussian_kde(vals)
        kde.set_bandwidth(kde_bw * np.std(vals) if np.std(vals) > 0 else 0.02)
        grid = np.linspace(vals.min(), vals.max(), 120)
        dens = kde(grid); dens = dens / max(dens.max(), 1e-9) * widths
        ax.fill_betweenx(grid, x0, x0 + dens, color=c, alpha=0.45, lw=0, zorder=2)
        ax.plot(x0 + dens, grid, color=c, lw=0.8, zorder=3)
        q1, q2, q3 = np.quantile(vals, [0.25, 0.5, 0.75])
        ax.plot([x0, x0+widths*0.55], [q1, q1], color="#22343C", lw=0.7, zorder=4)
        ax.plot([x0, x0+widths*0.55], [q3, q3], color="#22343C", lw=0.7, zorder=4)
        ax.plot([x0+widths*0.275, x0+widths*0.275], [q1, q3], color="#22343C", lw=1.4, zorder=4)
        ax.plot([x0+widths*0.175, x0+widths*0.375], [q2, q2], color="white", lw=1.6, zorder=5)
        jit = x0 + widths + 0.05 + rng.rand(min(len(vals), 400)) * 0.16
        samp = rng.choice(vals, min(len(vals), 400), replace=False)
        ax.scatter(jit, samp, s=1.6, color=c, alpha=0.5, lw=0, zorder=3)

def dot_forest(ax, ys, xs, err=None, colors=None, sizes=None, rings=None, stem_x0=None):
    """horizontal lollipop/forest; xs = values aligned with ys (list of str)."""
    x0 = stem_x0 if stem_x0 is not None else ax.get_xlim()[0]
    for i, (cat, v) in enumerate(zip(ys, xs)):
        c = colors[i] if colors is not None else INK
        if err is not None:
            ax.errorbar(v, i, xerr=err[i], fmt="none", ecolor=c, elinewidth=0.8,
                        capsize=1.6, capthick=0.8, zorder=4)
        ax.plot([x0, v], [i, i], color=c, lw=0.8, alpha=0.35, zorder=2)
        ax.scatter([v], [i], s=sizes[i] if sizes is not None else 22, color=c,
                   zorder=5, ec="white", lw=0.5)
        if rings is not None and rings[i]:
            ax.scatter([v], [i], s=(sizes[i] if sizes is not None else 22)*2.4,
                       fc="none", ec=GOLD, lw=1.1, zorder=6)

def bubble(ax, xs, ys, vals, texts=None, smin=210, smax=560, cmap=None, vmin=None, vmax=None):
    cmap = cmap or CMAP_SEQ
    vmin = np.min(vals) if vmin is None else vmin
    vmax = np.max(vals) if vmax is None else vmax
    span = max(vmax - vmin, 1e-9)
    for i, (x, y, v) in enumerate(zip(xs, ys, vals)):
        t = (v - vmin) / span
        s = smin + t * (smax - smin)
        c = cmap(0.15 + 0.8 * t)
        ax.scatter([x], [y], s=s, color=c, zorder=3, ec="white", lw=0.6)
        if texts is not None:
            ax.text(x, y, texts[i], ha="center", va="center", fontsize=7.0,
                    color=adapt_text(c), zorder=4)


TA = {"prot_t5_xl": "T5-XL", "esm2_650M": "650M", "esm2_150M": "150M", "esm2_35M": "35M", "ankh_base": "Ankh", "esm2_3B": "3B"}
CA = {"hfc": "hfc", "VRC2": "VRC2", "Cytomegalovirus": "CMV", "Lymphocryptovirus": "EBV", "Enterovirus": "Ent", "MyImm": "MyI"}

def save_fig(fig, name, dpi=600):
    pd = os.path.join(OUT, "assembled_figures"); pv = os.path.join(OUT, "preview")
    os.makedirs(pd, exist_ok=True); os.makedirs(pv, exist_ok=True)
    fig.savefig(os.path.join(pd, name + ".pdf"), bbox_inches="tight")
    fig.savefig(os.path.join(pd, name + ".svg"), bbox_inches="tight")
    fig.savefig(os.path.join(pd, name + ".png"), dpi=dpi, bbox_inches="tight")
    fig.savefig(os.path.join(pv, name + "_preview.png"), dpi=150, bbox_inches="tight")
    print("saved", name, flush=True)

# ---------------- advanced chart helpers ----------------
def ecdf_plot(ax, vals_list, styles, n=400):
    """step ECDFs; vals_list = [(array, style_dict), ...]"""
    for arr, st in vals_list:
        x = np.sort(np.asarray(arr, dtype=float))
        yy = np.arange(1, len(x) + 1) / len(x)
        step = np.linspace(0, 1, n)
        kw = pkw(st)
        if st.get("label"): kw["label"] = st["label"]
        ax.plot(np.quantile(x, step), step, **kw)

def boot_delta_auc(b, p_a, p_b, n_boot=300, seed=0, stat_fn=None):
    """bootstrap CI of AUROC(a) - AUROC(b); returns (point, lo, hi)."""
    rng = np.random.RandomState(seed)
    b = np.asarray(b); n = len(b)
    pt = roc_auc_score(b, p_a) - roc_auc_score(b, p_b)
    ds = []
    for _ in range(n_boot):
        idx = rng.randint(0, n, n)
        bb = b[idx]
        if len(np.unique(bb)) < 2: continue
        ds.append(roc_auc_score(bb, p_a[idx]) - roc_auc_score(bb, p_b[idx]))
    lo, hi = np.quantile(ds, [0.025, 0.975])
    return pt, lo, hi

def delta_forest(ax, names, deltas, los, his, colors=None, zero_line=True, fs_lab=5.4, fs_val=5.0):
    """horizontal forest with bootstrap CI caps + value labels."""
    for i, (nm, dv, lo, hi) in enumerate(zip(names, deltas, los, his)):
        c = colors[i] if colors is not None else INK
        ax.plot([lo, hi], [i, i], color=c, lw=2.2, solid_capstyle="round", zorder=4)
        ax.plot([lo, lo], [i - 0.14, i + 0.14], color=c, lw=1.0, zorder=4)
        ax.plot([hi, hi], [i - 0.14, i + 0.14], color=c, lw=1.0, zorder=4)
        ax.scatter([dv], [i], s=20, color=c, zorder=6, ec="white", lw=0.5)
        ax.text(hi + (hi - dv) + 0.004, i, "%+.3f" % dv, va="center", fontsize=fs_val, color=c)
    if zero_line:
        ax.axvline(0, color="#4A5B60", lw=0.8, ls="--", zorder=3)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=fs_lab)

def rank_slope(ax, models, metrics, values, colors=None, fs=5.0):
    """rank-slope chart: rows = metrics, columns = model ranks; values[metric][model].
    Model names are placed in a legend-free manner at the top row with alternating
    vertical offsets to avoid collisions."""
    nmet, nmod = len(metrics), len(models)
    colors = colors or [INK] * nmod
    for mi in range(nmet):
        yi = nmet - 1 - mi
        order = np.argsort(values[mi])[::-1]          # rank 0 = best
        ranks = np.empty(nmod, int); ranks[order] = np.arange(nmod)
        ax.axhline(yi, color="#E3E9EA", lw=0.5, zorder=1)
        if mi == 0:
            for mo in range(nmod):
                dy = 0.36 if mo % 2 == 0 else 0.78
                ax.text(ranks[mo], yi + dy, models[mo], ha="center", fontsize=fs,
                        color=colors[mo], rotation=20)
        for mo in range(nmod):
            ax.scatter([ranks[mo]], [yi], s=26, color=colors[mo], zorder=5, ec="white", lw=0.5)
        if mi > 0:
            order_p = np.argsort(values[mi - 1])[::-1]
            ranks_p = np.empty(nmod, int); ranks_p[order_p] = np.arange(nmod)
            for mo in range(nmod):
                ax.annotate("", xy=(ranks[mo], yi), xytext=(ranks_p[mo], yi + 1),
                            arrowprops=dict(arrowstyle="-|>", color=colors[mo], lw=0.7,
                                            alpha=0.55, shrinkA=2, shrinkB=2), zorder=3)
    ax.set_yticks(range(nmet))
    ax.set_yticklabels([m for m in metrics[::-1]], fontsize=7.6)
    ax.set_xticks([])
    ax.set_ylim(-1.6, nmet - 0.4)

def lift_curve(ax, b, y, p, style, ks=np.linspace(0.01, 0.30, 30)):
    """cumulative capture of top-y quantile vs random screening."""
    th_y = np.quantile(y, 0.90); ytop = (y >= th_y).astype(int)
    order = np.argsort(-p)
    cum = np.cumsum(ytop[order]) / max(ytop.sum(), 1)
    n = len(y)
    yy = np.interp(ks * n, np.arange(1, n + 1), cum)
    ax.fill_between(ks * 100, 0, yy, color=style.get("color", INK), alpha=0.045, zorder=1)
    ax.plot(ks * 100, yy, **pkw(style))
    return cum

def prec_at_k(ax, b, p, style, ks=np.linspace(0.02, 0.30, 15)):
    ks_out, prs = [], []
    o = np.argsort(-p)
    for k in ks:
        kk = max(int(len(p) * k), 1)
        ks_out.append(k * 100); prs.append(b[o[:kk]].mean())
    st = pkw(style)
    if style.get("label"): st["label"] = style["label"]
    ax.plot(ks_out, prs, **st)
    return np.array(prs)

def ann_heat(ax, mat, rowlabs, collabs, cmap=None, fs=5.0, vmin=None, vmax=None, fmt="%.2f"):
    """annotated heatmap with project diverging/sequential cmap."""
    cmap = cmap or CMAP_SEQ
    mat = np.asarray(mat, dtype=float)
    im = ax.imshow(mat, cmap=cmap, vmin=vmin, vmax=vmax, aspect="auto")
    ax.set_xticks(range(len(collabs))); ax.set_xticklabels(collabs, fontsize=fs, rotation=30, ha="right")
    ax.set_yticks(range(len(rowlabs))); ax.set_yticklabels(rowlabs, fontsize=fs)
    for i in range(mat.shape[0]):
        for j in range(mat.shape[1]):
            v = mat[i, j]
            ax.text(j, i, fmt % v, ha="center", va="center", fontsize=fs,
                    color=adapt_text(cmap((v - (vmin if vmin is not None else mat.min())) /
                                         max((vmax if vmax is not None else mat.max()) -
                                             (vmin if vmin is not None else mat.min()), 1e-9))))
    ax.grid(False)
    for s in ax.spines.values(): s.set_visible(False)
    return im

# FONTS_SCALED_135
