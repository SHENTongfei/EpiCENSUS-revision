# -*- coding: utf-8 -*-
"""Scale every explicit fontsize/labelsize in figure scripts by 1.35 (>=30% up),
plus rcParams defaults. Idempotent via marker comment."""
import io, re

SCALE = 1.35
FILES = [r"C:/EpiPrev/results/figures/source/_v4common.py",
         r"C:/EpiPrev/results/figures/source/plot_fig3_v3.py",
         r"C:/EpiPrev/results/figures/source/plot_fig4_v3.py",
         r"C:\EpiPrev/results/figures/source/plot_fig5_v3.py",
         r"C:/EpiPrev/results/figures/source/plot_fig6_v3.py",
         r"C:/EpiPrev/results/figures/source/plot_fig7_v3.py",
         r"C:/EpiPrev/results/figures/source/plot_fig8_v3.py"]

def bump(m):
    v = float(m.group(1)) * SCALE
    return "fontsize=%.1f" % v

def bump_ls(m):
    v = float(m.group(1)) * SCALE
    return "labelsize=%.1f" % v

for p in FILES:
    s = io.open(p, encoding="utf-8").read()
    if "FONTS_SCALED_135" in s:
        print("skip (already scaled):", p)
        continue
    s = re.sub(r"fontsize=([0-9]+(?:\.[0-9]+)?)", bump, s)
    s = re.sub(r"labelsize=([0-9]+(?:\.[0-9]+)?)", bump_ls, s)
    s = s.replace('"font.size": 7.2', '"font.size": 9.7')
    s = s.replace('"axes.titlesize": 7.6', '"axes.titlesize": 10.3')
    s = s.replace('"axes.labelsize": 7.2', '"axes.labelsize": 9.7')
    s = s.replace('"xtick.labelsize": 6.3', '"xtick.labelsize": 8.5')
    s = s.replace('"ytick.labelsize": 6.3', '"ytick.labelsize": 8.5')
    s = s.replace('"legend.fontsize": 5.9', '"legend.fontsize": 8.0')
    s = s.replace('fontsize=10.5, fontweight="bold"', 'fontsize=14.5, fontweight="bold"')
    s += "\n# FONTS_SCALED_135\n"
    io.open(p, "w", encoding="utf-8").write(s)
    print("scaled:", p)
