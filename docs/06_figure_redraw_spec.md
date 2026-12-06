# 图重建规范（Fig1–Fig8）

> 目标：满足 R1-5（Fig1/2 重画 + 生成方式说明）与 R2-7（可读性、面板字母、分辨率）。
> 原则：**先有 `results/revision/numbers.json`，再画图。** 图里每个数字都必须能追溯到它。

---

## 0. 全局样式（所有图统一）

| 项 | 规定 |
|---|---|
| 字体 | Arial 或 Helvetica；数学符号用 STIX/DejaVu 兼容字体 |
| 字号 | 轴标题 9 pt；刻度 7–8 pt；图例 7 pt；面板字母 **11 pt 加粗** |
| 线宽 | 数据线 1.2–1.5 pt；参考线 1.0 pt 虚线；坐标轴 0.8 pt |
| 颜色 | 色盲友好：`#1F4E9C`（主）、`#D55E00`（对比）、`#009E73`（第三）、`#CC79A7`（第四）、灰 `#7F7F7F` |
| 背景 | 纯白，无灰底、无阴影 |
| 导出 | ≥600 dpi；优先 PDF/ SVG；PNG 仅作预览 |
| 画布 | Fig3–8 双栏宽 180 mm；Fig1/2 单栏 90 mm 或 1.5 栏 140 mm |
| 面板字母 | 左上角，A/B/C…，**严格按阅读顺序（左→右、上→下）** |
| 裁切 | 无多余白边；`bbox_inches='tight'` |

```python
# figure_rebuild/style.py 已提供
import matplotlib as mpl
mpl.rcParams.update({
    "font.family": "Arial",
    "font.size": 8,
    "axes.titlesize": 9,
    "axes.labelsize": 9,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.linewidth": 0.8,
    "savefig.dpi": 600,
    "savefig.bbox": "tight",
    "pdf.fonttype": 42,
})
```

---

## Fig1 — 概念图（**必须完全重画**）

### 现状问题
- 2864×1824 px，3D 等距投影 + 发光/渐变 + 通用图标堆叠
- 信息冗余：同一流程画了两遍
- 明显的生成式插图特征（审稿人原话："noticeable characteristics commonly associated with AI-generated illustrations"）

### 重画规格
- **风格**：纯扁平矢量，2D，无阴影、无渐变、无发光。
- **结构**：单行 4 步流程 + 底部一行「输出」。
  1. **Cohort + peptide library**：血清样本图标（简化圆点/试管线稿）→ 肽库网格（小方块阵列）
  2. **Measurement**：PhIP-seq / peptide panel → 每肽的 reactivity 向量
  3. **Model**：序列 → PLM 编码器堆叠（6 个细长矩形）→ 融合 → 预测头
  4. **Output**：三类输出并列（immunoprevalence ranking / within-segment landscape / attribution）
- **文字**：每步 ≤6 个词；不要长句。
- **尺寸**：140 mm × 55 mm，600 dpi。
- **生成方式**：Illustrator / Inkscape 手绘；或 matplotlib `patches` 绘制。
- **图注必须写**：`Figure 1 was drawn manually in [software]; no generative model was used for this schematic.`

### 验收
- [ ] 无 3D、无渐变、无 emoji
- [ ] 4 步流程一眼可读
- [ ] 600 dpi
- [ ] 图注含生成方式声明

---

## Fig2 — 架构图（**重画或大幅清理**）

### 现状问题
- 1724×1060 px（约 250 ppi，低于数据图）
- 大量 emoji 图标（❄️ 冻结、🔒 锁、🪖 头盔等）→ 观感不专业
- 6 个圆角卡片 + 底部 inset + 右侧图例，信息密度过高
- 审稿人明确指出分辨率低

### 重画规格
- **风格**：扁平块图，直角或 2 px 圆角；**删除所有 emoji**，改用简单线稿符号（雪花可用 `*` 形六角线稿，锁用矩形+半圆）。
- **布局**：顶部 6 列（A–F）：
  - A Input（peptide sequence + cohort label）
  - B Six frozen encoders（6 行，每行：名称 / 维度 / 池化 / z-score）
  - C Feature blocks（27 维理化 + 580 维手工）
  - D Feature fusion（concat 维数标注）
  - E Prediction head（MLP 层 + 三个损失）
  - F Hybrid output（70/15/15）
- **底部 inset**：P3 迁移流程（source-trained → target calibration 20% → held-out 80% → 5-seed ensemble）。
- **尺寸**：180 mm × 110 mm，≥600 dpi，矢量。
- **图注**：说明冻结/不冻结的部分；说明生成方式。

### 验收
- [ ] 无 emoji
- [ ] 每列宽度一致，箭头方向单一
- [ ] ≥600 dpi
- [ ] inset 与主图用虚线框分隔

---

## Fig3 — 内部基准（**重排 + 改图注 + 重算**）

### 现状问题（已实证）
1. 面板实际为 **A–J 共 10 个**，但图注描述 **A–L 共 12 个** → 图注与面板不符。
2. **E 在 F 的右边**（阅读顺序错）。
3. 图注中 I = prevalence by decile、J = ECDF，但实际 I = hexbin、J = model×metric bubble → 描述错位。
4. 图内 D-RF = 0.827，Table 3 = 0.8295 → 数值不一致。
5. 刻度标签、EF=1 线、lollipop 注记偏小。

### 重画规格
- **面板顺序（严格 A–J）**：
  - A ROC（EpiCENSUS / D-RF / RF / BP3 / MHF）
  - B PR 曲线
  - C 校准图
  - D 富集曲线（EF vs Top-K%），标注 EF=1 参考线（1.2 pt 深灰虚线）
  - E 单塔 AUROC 条形/点图
  - F 迁移瀑布（0-shot → naive → scratch → P3）
  - G 分数分布（raincloud 或 violin）
  - H AUROC 森林图（含 95% CI）
  - I hexbin（observed vs predicted prevalence）
  - J 模型 × 指标气泡矩阵
- **布局**：2 行 × 5 列 或 3 行 × 4 列；保证 A→J 从左到右、从上到下。
- **数值**：全部来自 `numbers.json`；D-RF 用 0.8295（或重算值）。
- **图注**：逐面板一句话，与面板内容一一对应；**删除 K/L 描述**。
- **字号**：lollipop 注记改为直接标数值（7 pt），或移到右侧留白。

### 验收
- [ ] 面板字母连续 A–J，顺序正确
- [ ] 图注 10 条，与 10 个面板一一对应
- [ ] 图内每个数字 = Table 3 对应值
- [ ] EF=1 线可见
- [ ] 刻度可读（打印 A4 时）

---

## Fig4 — VRC2 外部（**重算 + 重画**）

### 现状问题（已实证）

| 位置 | 图中 | Table 3/4 | 处置 |
|---|---|---|---|
| A RandomForest | 0.831 | 0.8608 | 用重算值，图/表同步 |
| A HistGradBoost | 0.786 | 0.8614 | 同上 |
| A BepiPred-3.0 | 0.629 | 0.4269 | 先做方向核查（E6），再定 |
| F naive | 0.8673 | 0.8654 | 统一 |
| F scratch | 0.8838 | 0.8832 | 统一 |
| F P3 | 0.8918 | 0.8872 | 统一 |

### 重画规格
- 面板 A–J 保持现有逻辑，但：
  - 所有数值从 `numbers.json` 读取；
  - 图例中的 AUROC 值直接由脚本计算，**禁止手写**；
  - 分组评测后，A 面板同时画 random / grouped 两组点（或补一个 A' 面板）。
- F 瀑布：明确标注是「matched 3-seed」还是「5-seed ensemble」，并在图注写清口径。
- J：bootstrap ΔAUROC 的 95% CI，注明重采样次数（2000）。
- 字号/线宽按 §0。

### 验收
- [ ] 图内每个值 = 表对应值（脚本断言）
- [ ] F 面板口径与表 4 一致
- [ ] 分组结果已体现

---

## Fig5 — MyImm 外部

- 与 Fig4 同规格。
- **数值与 R2-3 的裁决联动**：若 MyImm 描述降级，图注与正文同步改。
- 面板 I（按十分位的 prevalence）需确认 x 轴含义与标签一致。

### 验收
- [ ] 面板字母与图注一一对应
- [ ] 所有数值来自 `numbers.json`
- [ ] 「infant」相关措辞已按裁决处理

---

## Fig6 — 消融

- 面板 A–L（当前图注列到 L，需确认实际面板数）。
- 数值来自 `results/revision/ablation_*.json`。
- 单塔 0.851–0.871 的区间要在图上标出。
- 去掉理化块 Δ=0.0001、全 30 维 Δ=0.0005 —— 图注要写清「差异在噪声量级」。
- 迁移瀑布与 Fig4F 二选一保留，避免重复。

### 验收
- [ ] 面板数 = 图注描述数
- [ ] Δ 值与 Table 4 一致
- [ ] 字号可读

---

## Fig7 — 可解释性

- 面板 A–J。
- attribution 百分比（ESM2-3B 37–41%）需与正文一致。
- IG vs SHAP 一致性图要标相关系数。
- 热图 colorbar 字号 ≥7 pt。

### 验收
- [ ] 正文百分比 = 图内数值
- [ ] colorbar 可读
- [ ] 面板字母连续

---

## Fig8 — Landscape

- 面板 A–?。
- within-segment median AUROC 0.9271（IQR 0.84–0.97）、Spearman 0.683、27,913 variants 等数字需与正文一致。
- 箱线图/散点不要过密；必要时降采样并注明。

### 验收
- [ ] 所有统计量 = `numbers.json`
- [ ] 面板字母连续
- [ ] 导出 ≥600 dpi

---

## 附：图注改写模板

```latex
\caption{\textbf{Short declarative title.}
(\textbf{A}) What is plotted, axes, units, n.
(\textbf{B}) ...
...
All panels were generated from the frozen result set in \texttt{results/revision/numbers.json}.
Panels were redrawn at page size; panel letters follow the reading order.
[For schematics] This schematic was drawn manually in [software]; no generative model was used.
}
```

---

## 附：提交前图检查清单

- [ ] 8 张图全部 ≥600 dpi（或用矢量 PDF）
- [ ] 每张图的面板字母连续且与图注一一对应
- [ ] 每张图内没有手写数字（全部脚本生成）
- [ ] 打印 A4 后刻度可读
- [ ] 色盲友好（用灰度打印检查一次）
- [ ] Fig1/Fig2 图注含生成方式声明
- [ ] 图内数值与 `numbers.json` 一致（脚本断言）
