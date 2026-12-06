# 修改操作手册（六步，命令级）

> 目标：从 clone 到可以提交，每一步都有命令、有输入输出、有验收标准。
> 配套：`README.md`（阅读顺序）、`docs/03`（染色）、`docs/09`（提交检查）。

---

## 第 0 步 · 环境（10 分钟）

```bash
git clone https://github.com/SHENTongfei/EpiCENSUS-revision.git
cd EpiCENSUS-revision

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

**说明**
- 不需要 GPU：嵌入已经放在 Release，统计与绘图都CPU可跑。
- 只有重抽嵌入才需要 GPU，本次返修不需要。

**验收**
```bash
python -c "import numpy, pandas, scipy, sklearn, matplotlib; print('ok')"
```

---

## 第 1 步 · 拉大文件（10–40 分钟，取决于网速）

```bash
bash scripts/fetch_release_assets.sh
```

它会做四件事：
1. 从 Release 下载 8 个核心资产；
2. 下载 hfc 的 2 个分卷，`cat` 后解包到 `data/hfc_embeddings/`；
3. 下载 bp3 的 6 个分卷，`cat` 后解包到 `data/bp3_residue/`；
4. 调 `verify_checksums.py` 校验。

**只想要核心（不拉 8 GB 的 bp3）**
```bash
bash scripts/fetch_release_assets.sh core
```

**验收**
```bash
python scripts/verify_checksums.py --manifest docs/checksums_release.txt
# 期望：OK=16  MISMATCH=0
```

---

## 第 2 步 · 重建数字源（2 分钟）

```bash
python code/revision/build_numbers.py
```

产出三个文件：
- `results/revision/numbers.json` ← **唯一数字源**
- `results/revision/numbers_reconciliation.md` ← 22 条对账
- `results/revision/run_registry.md` ← 多轮实验登记

**验收**
```bash
python -c "
import json;d=json.load(open('results/revision/numbers.json'))
print('T3 EpiCENSUS:', d['table3_baselines']['EpiCENSUS'])
print('T4 full P3 :', d['table4_ablations']['full_p3'])
"
# 期望：internal 0.8615 / vrc2 0.8917 / myimm 0.8597；full_p3 0.8872 ± 0.0011
```

> ⚠ 这一步只是**汇总已有结果**。审稿人要求的新实验（分组评测、显著性、EF 重算）还没跑，见第 2.5 步。

---

## 第 2.5 步 · 补跑审稿人要求的实验（按需 1–3 天）

顺序执行 `docs/05_experiment_todo.md`：

| 编号 | 任务 | 产出 | 必做？ |
|---|---|---|---|
| E1 | 外部按抗原聚类分组重划 | `grouped_vrc2.json` / `grouped_myimm.json` | ✅ R2-1 |
| E2 | 配对 bootstrap + DeLong | `significance_tests.csv` | ✅ R2-2 |
| E3 | 校准比例 10/20/30/40% 扫描 | `calibration_sweep.csv` | ✅ R1-3 |
| E4 | EF@10 按统一端点重算 | `ef_recomputed.csv` | ✅ R2-4 |
| E5 | 汇总新数字进 `numbers.json` | 更新后的 `numbers.json` | ✅ |
| E6 | BepiPred 分数方向核查 | `orientation_check.csv` | ✅ R2-6 |
| E7 | MyImm 溯源裁决 | 作者拍板 | ⛔ 阻断 |
| E8 | 伦理声明统一 | 正文 + 声明表 | ✅ |
| E9 | 图重建 | Fig1–Fig8 | ✅ |

**E5 之后必须重跑一次 `build_numbers.py`**，让 `numbers.json` 吸收新结果。

---

## 第 3 步 · 改正文（核心，1–2 天）

### 3.1 只改这个文件

```
manuscript/revised/main.tex
```

**不要碰** `manuscript/submitted/`（投稿原件）。

### 3.2 染色宏已就绪

`main.tex` 第 14–16 行：

```latex
\definecolor{revblue}{HTML}{1F4E9C}
\newcommand{\rev}[1]{\textcolor{revblue}{#1}}
\newcommand{\revnew}[1]{\textcolor{revblue}{\textbf{#1}}}
```

用法：

```latex
% 改一个词
the two assay formats \rev{(PhIP-seq and a peptide panel)}

% 改一个数字（只包住变化的字符）
RandomForest & 0.7997 & \rev{0.8608} & 0.8078 \\

% 新增一整句
\revnew{We have added paired bootstrap tests to quantify this margin.}
```

### 3.3 逐处改哪里（按行号定位）

| 审稿意见 | 文件位置 | 行号（提交版） | 改什么 |
|---|---|---|---|
| R1-1 | Introduction 末段 + Discussion 首段 | ~60 / ~330 | 新增「四点方法学贡献」 |
| R1-2 | Introduction 第二段 | ~55 | 补 DiscoTope-3.0 / ProSiteHunter / BLMPred / RLEAAI / MultiSAAI |
| R1-3 | Methods 统计段 + Results | ~140 / ~300 | 配对检验 + 校准比例扫描 |
| R1-4 | Table 3 / Table 4 / Fig3–5 图注 | 219 / 305 / 203 / 265 | 全部数值统一 |
| R1-5 | Fig1 / Fig2 图注 | 图注处 | 重画说明 + AI 声明 |
| R2-1 | Methods「Cohorts, labels, and splits」 | ~80–95 | 外部改为按抗原聚类分组 |
| R2-2 | Results 外部段 + Table 3 表注 | ~250 | 配对检验结果 |
| R2-3 | Methods 队列段 + Ethics + Data availability | 88 / 393 / 396 | MyImm 出处 + 伦理统一 |
| R2-4 | Methods EF 公式 + Table 2 + Abstract | 138 / ~190 / 43–45 | 定义端点 + 重算 + 改 5.5 |
| R2-5 | Methods 2.3 + Discussion Limitations | 理化块处 | 改保留理由 |
| R2-6 | Results BP3 段 + "two serological platforms" | 59 | 方向核查 + 平台表述 |
| R2-7 | Fig2–Fig8 图注 + Related work | 图注 / ~50 | 面板对齐 + 字号 + AntiFormer |

> 行号是**提交版**的，改完后请用 `grep -n` 重新定位，不要盲信行号。

### 3.4 绝对不标蓝的内容

- 自己发现的笔误、单复数、标点
- 编号错位（如 `n=5742` —— 已确认它是对的，不要动）
- 占位符 `[To be completed by the authors.]`（Author Contributions / Funding / Acknowledgments）
- 非审稿人点名的补充文献
- Data availability 里的仓库名

### 3.5 编译

```bash
cd manuscript/revised
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

**验收**
- 0 error
- 打开 PDF，确认蓝色可见
- 没有溢出、没有缺字

---

## 第 4 步 · 重画图（2–4 天）

### 4.1 先看两张表

| 文件 | 作用 |
|---|---|
| `docs/11_figure_issue_matrix.md` | **哪张图的哪个子图有问题** |
| `docs/06_figure_redraw_spec.md` | 每张图的尺寸、字号、面板顺序、验收 |

### 4.2 硬性要求

- 所有数值从 `results/revision/numbers.json` 读，**禁止手写**
- 面板字母按阅读顺序 A→…
- 图注条目数 = 实际面板数
- ≥600 dpi 或矢量 PDF
- Fig1/Fig2 **整图重画**（不是锐化/放大）

### 4.3 最要紧的三处

| 位置 | 现状（错） | 正确 |
|---|---|---|
| Fig4A RandomForest | 0.831 | **0.8608** |
| Fig4A HistGradBoost | 0.786 | **0.8614** |
| Fig4A BepiPred-3.0 | 0.629 | **0.4269** |

### 4.4 输出位置

```
manuscript/revised/Fig3_internal_benchmark.png
manuscript/revised/Fig4_external_vrc2.png
...
manuscript/revised/figure1.png
manuscript/revised/figure2.png
```

**验收**：`docs/06` 末尾的图检查清单逐项打勾。

---

## 第 5 步 · 写回复信（1–2 天）

### 5.1 生成成稿

```bash
cp docs/04_response_letter_template.md docs/response_letter_final.md
```

然后逐块填 `[[ ]]` 占位符。

### 5.2 结构（每条三段）

```
Comment X.X
[审稿人原话，黑色斜体]

Response
[我们的回复，黑色]

Revised text
"[修订后原文，蓝色]"
(位置：p. X, lines Y–Z)
```

### 5.3 标蓝规则

- **只给「引用的修订后原文」上蓝**
- 审稿人原话保持黑色
- 页码/行号黑色
- 正文里的蓝必须与信里的蓝逐字一致

Markdown 写法：

```markdown
<span style="color:#1F4E9C">RandomForest AUROC on VRC2 is now 0.8608 in both Figure 4A and Table 3.</span>
```

### 5.4 语气

- 感谢，但不道歉
- 不出现 `mistake / error / apologize / misconduct`
- 图表不一致的解释：多轮实验迭代、数值留在不同位置，现已统一（见 `HANDOFF.md` §11.3）
- 致谢句不要重复（句库在 `docs/02` §0.3）

### 5.5 阻断项

写 R2-3 之前，必须先确认 `docs/DECISIONS.md` D-001（MyImm 描述）已被作者裁决。**未裁决不要写**。

---

## 第 6 步 · 自检与提交（半天）

逐项打勾：`docs/09_submission_checklist.md`

最低限度：

```bash
# 1) 旧数字残留检查（应为 0 命中）
grep -rn "0\.831\|0\.786\|0\.629\|5\.50\|4\.82\|0\.8918\|0\.8918" manuscript/revised/ | wc -l

# 2) 数字源可重建
python code/revision/build_numbers.py

# 3) 染色数量与预期一致（12 组）
grep -c '\\rev{' manuscript/revised/main.tex

# 4) 编译
cd manuscript/revised && pdflatex -interaction=nonstopmode main.tex | tail -3
```

提交到 Frontiers：
1. 登录 → Manuscript 2009787
2. Interactive Review 逐条回复 R1 / R2
3. 上传修订稿（含蓝色标注）
4. 上传 response letter（review-only 槽位）
5. 逐张上传图（**不要一次多张**，Frontiers 会拒绝）
6. 检查 Ethics / AI-use 声明页
7. **Submit all comments**
8. **Re-submit manuscript**

---

## 附：常见错误

| 症状 | 原因 | 处理 |
|---|---|---|
| `pdflatex` 找不到图 | 图没放在 `revised/` 根目录 | 按 §4.4 放好 |
| 蓝色不显示 | `xcolor` 未加载或宏被覆盖 | 检查第 12–16 行 |
| `numbers.json` 是 null | 对应 results 文件缺失 | 先拉 Release |
| `fetch_release_assets.sh` 报 404 | 资产名改了 | 用 `gh release view v1.0-revision` 看实际名字 |
| 回复信与正文对不上 | 只改了一边 | 用 §6 的 grep 对账 |
