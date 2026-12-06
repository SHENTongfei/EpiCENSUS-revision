# 原绘图代码（**不完整，请务必读完**）

## 结论先行

> **Fig3–Fig8 的原始绘图脚本在项目里不存在。**
> 这里收录的是「与图相关的所有还能找到的代码」，它们**不能**直接重画出 Fig3–Fig8。
> 接手者必须按 `docs/06_figure_redraw_spec.md` 用 `results/revision/numbers.json` **重建绘图脚本**。

---

## 证据

| 检查项 | 结果 |
|---|---|
| 全仓库 `savefig` 出现次数 | **1 次**，且只在 `_dbg_fig5F.py`（调试脚本） |
| 搜索 `Fig3_internal_benchmark.png` 等文件名 | 只出现在**稿件组装脚本**里（拼 LaTeX），不是在画图 |
| `results/figures/` | 只有空的 `metadata/ output/ qa_reports/ source/` 子目录 |
| 交付的 PNG | 8 张成品图（`manuscript/submitted/`），无源数据/无脚本 |

因此：**图是成品，代码没留下。** 这本身就是要告诉接手者的事实，不要假装代码齐全。

---

## 本目录文件说明

### 1) 稿件组装（会引用图文件名，但不画图）

| 文件 | 作用 |
|---|---|
| `build_frontiers_manuscript.py` | 组装 Frontiers 版 `main.tex`；里面写死了 `Fig3_internal_benchmark.png` … `Fig8_discovery.png` 的路径与图注 |
| `build_frontiers_v2.py` | 同上，v2 |
| `build_frontiers_main.py` | 同上，main 版 |
| `finalize_manifest.py` | 汇总表/图清单 |
| `final_audit.py` | 终检（图表数量、引用） |
| `generate_report.py` | 生成报告 |
| `restructure_epicensus.py` | 早期重构，引用 `figure1.png` / `figure2.png` |

> 这些文件是**理解图注与表格如何被拼进 LaTeX**的最佳线索。改图注时以它们为准。

### 2) 渲染 / 检查（LaTeX 层面）

| 文件 | 作用 |
|---|---|
| `render_check11.py` | 编译并检查页面溢出 |
| `fresh_compile_render.py` | 全新编译 |
| `render_fin.py` | 最终渲染检查 |
| `make_sheets.py` | 生成缩略图/拼版预览 |
| `zoom19.py` / `zoom_p7.py` | 局部放大检查 |
| `fix_keyfont_figs.py` | 修图内字体 |
| `postbuild_figs.py` / `constrain_figs.py` | 图尺寸约束 |
| `extract_figs.py` / `fix_figpaths.py` / `peek_fig3.py` / `swap_fig12.py` / `inline_figures.py` / `_fig_inventory.py` | 图路径/清单/替换工具 |

### 3) 唯一的绘图相关脚本（调试用）

| 文件 | 作用 | 能否复用 |
|---|---|---|
| `_dbg_fig5F.py` | 调试 Fig5F 的单个面板 | ❌ 只画一个面板，不能生成整图 |

```python
# _dbg_fig5F.py 的核心（唯一的 savefig）
plt.savefig(r"C:/EpiPrev/results/figures/_dbg_fig5F.png", dpi=160)
```

---

## 接手者该怎么做

1. **不要试图修复这些脚本**——它们不是绘图脚本。
2. 打开 `docs/06_figure_redraw_spec.md`，按面板清单重写：
   - `figure_rebuild/fig3_internal.py`
   - `figure_rebuild/fig4_vrc2.py`
   - …
3. 所有数值从 `results/revision/numbers.json` 读取。
4. 参考 `build_frontiers_v2.py` 里的**图注原文**，保证新图注与面板一一对应。
5. 生成后与 `manuscript/submitted/Fig*.png` 对照，确认布局与信息没有丢失。

---

## 重要提醒

- 图里**不能有手写数字**。所有数字来自 `numbers.json`。
- 图注里**不能描述不存在的面板**（Fig3 的 K/L 就是这样出的错）。
- 导出 **≥600 dpi** 或矢量 PDF。
- Fig1/Fig2 必须**完全重画**，不能只做锐化/放大。
