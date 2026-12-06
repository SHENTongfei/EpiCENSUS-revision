"""Shared Matplotlib style for all EpiCENSUS revision figures.

Import this at the top of every figure script:

    from style import apply_style, PALETTE, panel_label, save

All figures must be exported through `save()` so that DPI, bbox and font
embedding stay consistent.
"""
import os
import matplotlib as mpl
import matplotlib.pyplot as plt

PALETTE = {
    "primary": "#1F4E9C",     # EpiCENSUS
    "contrast": "#D55E00",    # strongest baseline
    "third": "#009E73",
    "fourth": "#CC79A7",
    "neutral": "#7F7F7F",
    "light": "#D9D9D9",
    "dark": "#2B2B2B",
}

SERIES = [
    PALETTE["primary"],
    PALETTE["contrast"],
    PALETTE["third"],
    PALETTE["fourth"],
    PALETTE["neutral"],
]


def apply_style():
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
        "font.size": 8,
        "axes.titlesize": 9,
        "axes.labelsize": 9,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "legend.fontsize": 7,
        "axes.linewidth": 0.8,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": False,
        "xtick.major.width": 0.8,
        "ytick.major.width": 0.8,
        "xtick.major.size": 3,
        "ytick.major.size": 3,
        "lines.linewidth": 1.3,
        "lines.markersize": 3.5,
        "savefig.dpi": 600,
        "savefig.bbox": "tight",
        "savefig.pad_inches": 0.02,
        "pdf.fonttype": 42,
        "ps.fonttype": 42,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "legend.frameon": False,
    })


def panel_label(ax, letter, x=-0.10, y=1.04):
    """Place an 11-pt bold panel letter in axes coordinates."""
    ax.text(x, y, letter, transform=ax.transAxes,
            fontsize=11, fontweight="bold", va="bottom", ha="left")


def save(fig, outdir, stem):
    """Save both PDF (vector) and PNG (600 dpi) into outdir."""
    os.makedirs(outdir, exist_ok=True)
    pdf = os.path.join(outdir, stem + ".pdf")
    png = os.path.join(outdir, stem + ".png")
    fig.savefig(pdf)
    fig.savefig(png, dpi=600)
    print("wrote", pdf, "and", png)
    return pdf, png
