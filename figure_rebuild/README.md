# figure_rebuild — 图重建工作区

> 原项目**没有** Fig3–Fig8 的绘图脚本（已核实：全仓库只有 1 个 `savefig`，且是调试脚本）。
> 本目录用于重建一套可复现的绘图脚本。

## 约定

1. **唯一数据源**：所有图只能从 `results/revision/numbers.json` 取数。
   ```python
   import json
   N = json.load(open("results/revision/numbers.json"))
   auroc = N["table3_baselines"]["EpiCENSUS"]["vrc2"]
   ```
2. **样式**：`from style import apply_style, PALETTE, panel_label, save`
3. **输出**：`manuscript/revised/figures/FigN_*.pdf` + `.png`（600 dpi）
4. **面板字母**：必须按阅读顺序 A→…，用 `panel_label(ax, "A")`
5. **禁止手写数字**：任何 `ax.text(0.831, ...)` 都是错误，必须从 `N` 读。

## 建议的文件划分

```
figure_rebuild/
├── style.py
├── build_numbers.py          # E5：从 results/ 汇总 numbers.json
├── fig1_concept.py           # 手绘/patches
├── fig2_architecture.py      # 手绘/patches
├── fig3_internal.py          # A–J
├── fig4_vrc2.py              # A–J
├── fig5_myimm.py
├── fig6_ablations.py
├── fig7_interpretability.py
├── fig8_landscape.py
└── run_all.py
```

## 验收（每张图）

- 面板字母连续、顺序正确
- 图注条目数 = 面板数
- 所有数值来自 `numbers.json`
- 导出 ≥600 dpi（或矢量 PDF）
- 打印 A4 后刻度可读

详见 `docs/06_figure_redraw_spec.md`。
