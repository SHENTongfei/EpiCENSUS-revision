# -*- coding: utf-8 -*-
import os, sys
import numpy as np
sys.path.insert(0, r"C:/EpiPrev/results/figures/source")
from _v4common import *

set_style()
d = load_myimm()
b = d["b"]
NEUT = "#C7D2D5"
groups = [d["ens"][b == 1], d["ens"][b == 0], d["rf"][b == 1], d["rf"][b == 0]]
for nm, g in zip(["ens_pos", "ens_neg", "rf_pos", "rf_neg"], groups):
    print(nm, "n=%d min=%.4f max=%.4f mean=%.4f std=%.4f" % (len(g), g.min(), g.max(), g.mean(), g.std()))
fig, ax = plt.subplots(figsize=(4, 3))
raincloud(ax, groups, [INK, NEUT, TERRA, "#EBD3CB"], [0.0, 0.62, 1.5, 2.12])
print("after raincloud ylim:", ax.get_ylim(), "xlim:", ax.get_xlim())
ax.set_xticks([0.31, 1.81]); ax.set_xticklabels(["EpiPrev", "RandomForest"])
from matplotlib.patches import Patch
hd = [Patch(fc=INK, alpha=0.45, label="reactive"), Patch(fc=NEUT, alpha=0.7, label="non-reactive")]
ax.legend(handles=hd, loc="upper left", fontsize=5.2, bbox_to_anchor=(0, 1.04))
ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
ax.set_ylabel("Predicted score"); ax.set_xlim(-0.25, 2.7)
print("final ylim:", ax.get_ylim())
fig.savefig(r"C:/EpiPrev/results/figures/output/preview/dbg_fig5F.png", dpi=150)
print("saved dbg")
