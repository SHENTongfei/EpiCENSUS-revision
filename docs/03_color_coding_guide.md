# 修改标色操作手册（修订稿 + 回复信）

> **这是硬性规范。** 做错会导致两种后果：要么该标的地方没标（审稿人找不到改动），要么不该标的地方标了（主动暴露额外问题）。
> 适用对象：修订稿 `manuscript/revised/main.tex`、回复信 `response_letter`。

---

## 1. 一句话原则

> **只给「审稿人明确提出/指出」的问题所对应的改动上色。我们自己顺手改的东西，一律保持黑色，且不在回复信里提。**

---

## 2. 颜色约定

| 颜色 | 含义 | 用在哪 |
|---|---|---|
| **蓝色**（`blue` / `#1F4E9C`） | 应审稿人要求而**修改**的文字 | 修订稿正文 + 回复信中的引用 |
| **蓝色加粗**（`blue!70!black` + bold） | 应审稿人要求而**新增**的整句/整段 | 同上 |
| **黑色** | 未改动，或我们**静默修正**的内容 | 全部 |

> 不要用红色、黄色高亮、荧光笔。红色通常被理解为「严重问题/争议」，黄色高亮打印后不可读。

---

## 3. 哪些改动必须标蓝（逐条清单）

按 `docs/02_response_strategy.md` 的编号：

- [ ] R1-1：Introduction 新增的「四点方法学贡献」段；Discussion 开头改写段
- [ ] R1-2：Introduction 新增的 PLM 表位/抗体预测文献段
- [ ] R1-3：Methods/Results 中新增的显著性检验与校准比例扫描描述；相关表注
- [ ] R1-4：**Table 2/3/4 中所有被修正的数字**；Fig3/4/5 图注；正文中所有被修正的数值句
- [ ] R1-5：Fig1/Fig2 图注中的「生成方式」说明；AI 使用声明
- [ ] R2-1：Methods「外部评测」整段（分组划分）；Table 3 外部列；Fig4/5 图注
- [ ] R2-2：Methods 统计段；Table 3/6 相关行；Results 中显著性句
- [ ] R2-3：Methods 队列段（MyImm 描述）；Ethics statement；Data availability；Frontiers 声明表（另附）
- [ ] R2-4：Methods EF 定义公式段；Table 2 EF@10 列；Abstract / Results / Discussion 中所有 "5.5-fold" 句
- [ ] R2-5：Methods 2.3 理化块理由句；Discussion Limitations
- [ ] R2-6：Methods/Results 中 BP3 方向说明；Introduction/Results 中 "two serological platforms" 句
- [ ] R2-7：Fig3–8 图注；Fig2 分辨率说明；Related work 中 AntiFormer 句

**共 12 组。** 回复信里每条也要引用对应的蓝色文本。

---

## 4. 哪些改动**绝对不标**（静默修正清单）

| 类型 | 例子 | 处理 |
|---|---|---|
| 我们发现的笔误 | 拼写、单复数、标点 | 直接改，黑色 |
| 编号错位 | Fig4J 的 `n=5742` vs 正文 `5,781` | 直接改成正确值，黑色 |
| 占位符 | `[To be completed by the authors.]`（Author Contributions / Funding / Acknowledgments） | 补全，黑色 |
| 我们自己想补的文献 | 非审稿人点名 | 加入，黑色，回复信不提 |
| 格式统一 | 数字小数位、单位、缩写首次定义 | 直接改，黑色 |
| Data availability 的仓库名 | Zenodo → GitHub | 直接改，黑色（但若审稿人问 provenance 则另说） |

> **判断标准**：如果这句话/这个数字的变化，不能对应到审稿人某一条原话，就不标。

---

## 5. LaTeX 具体做法（修订稿）

### 5.1 在导言区加宏包

在 `main.tex` 的 `\documentclass` 之后、`\begin{document}` 之前加入：

```latex
\usepackage{xcolor}
\definecolor{revblue}{HTML}{1F4E9C}
\newcommand{\rev}[1]{\textcolor{revblue}{#1}}
\newcommand{\revnew}[1]{\textcolor{revblue}{\textbf{#1}}}
```

> 如果模板已经加载了 `xcolor`，不要重复加载；只加 `\definecolor` 和两个 `\newcommand`。

### 5.2 修改文字的写法

**改一个词/短语**：

```latex
% 原文
the two serological platforms
% 改为
the two assay formats \rev{(PhIP-seq and a peptide panel)}
```

**改一个数字**：

```latex
% 原文
RandomForest & 0.7997 & 0.8608 & 0.8078 \\
% 改为（只标被改的那个）
RandomForest & 0.7997 & \rev{0.8310} & 0.8078 \\
```

> 规则：**只包住真正变化的字符**，不要把整行/整句包起来。审稿人需要一眼看到「哪里变了」。

**新增一整句**：

```latex
\rev{We have added paired bootstrap tests to quantify this margin.}
```

**新增一整段**：整段用 `\rev{...}` 包住即可（内部可以正常换行、正常用 `\cite`）。

**删除内容**：LaTeX 里不要用删除线（会干扰排版）。删除的东西**不标色**，直接在回复信里说明「we removed X」。

### 5.3 表格里的注意事项

- `\rev{}` 可以放在 `tabular` 单元格内，但要确保没有破坏 `&` 对齐。
- 如果整列都改了，逐格包，不要包整行。
- 表注（`\caption`）里的改动同样要包。

### 5.4 图注里的注意事项

```latex
\caption{... \rev{Panels were regenerated from a single frozen result set; panel letters now follow the reading order.} ...}
```

### 5.5 编译检查

```bash
pdflatex main.tex && pdflatex main.tex && pdflatex main.tex
```

- 必须 0 error（warning 可接受）。
- 打开 PDF，确认蓝色可见、无溢出、无缺字。

---

## 6. Overleaf 具体做法

项目链接（作者持有）：`https://cn.overleaf.com/project/6a91b0ad9c5f584768261bf621`

1. 打开项目 → `main.tex`。
2. 在导言区粘贴 §5.1 的三行（`xcolor` 若已存在则只加后两行）。
3. 按 §5.2 的方式包改动。
4. 点 **Recompile**，确认 PDF 里蓝色正常显示。
5. **不要**用 Overleaf 的 "Track changes" 代替颜色：两者可以并用，但颜色是必须的。
6. 若 Overleaf 免费版编译超时：把 `\rev` 用法控制在必要范围，或本地编译后上传 PDF。

> 如果接手者没有 Overleaf 权限：直接在 `manuscript/revised/main.tex` 本地改，编译出 PDF 后交给作者上传。**不要**因为没权限就跳过染色。

---

## 7. Word 版本（如果最终提交要求 docx）

1. 用修订模式（Track Changes）走一遍，接受所有修订。
2. 选中应审稿人要求修改的文字 → `开始 → 字体颜色 → 蓝色`。
3. 新增句子用**蓝色 + 加粗**。
4. 静默修正保持黑色。
5. 在文首加一行图例：
   > *Blue text indicates changes made in response to reviewer comments.*

---

## 8. 回复信里的标色

### 8.1 结构

每条回复分三块：

```
Comment 1.4
[审稿人原话，斜体，黑色]

Response
[我们的回复，黑色]

Revised text (blue in the manuscript)
"[引用修订后的原文，蓝色]"
(Results, p. X, lines Y–Z)
```

### 8.2 规则

- **只给引用的修订后原文上色**，不要给整段回复上色。
- 审稿人原话保持黑色斜体（不要染色，否则读者分不清谁说的）。
- 页码/行号用黑色。
- 如果一条回复涉及多处修改，逐处引用、逐处标蓝。

### 8.3 Markdown 写法（推荐）

```markdown
**Comment 1.4**

> Several numerical results in Figures 3-5 are inconsistent ...

**Response.** We thank the reviewer for this careful check. ...

**Revised text.**

<span style="color:#1F4E9C">RandomForest AUROC on VRC2 is now reported as 0.8310 in both Figure 4A and Table 3.</span>
```

### 8.4 Word 写法

- 引用段落设为蓝色。
- 加一行图例：*Blue = revised text.*
- 不要用批注代替颜色。

---

## 9. 最终自检（提交前必做）

- [ ] 全文搜索 `\rev{` 的数量，与 §3 的 12 组一一对应（不多不少）。
- [ ] 打开 PDF，随机抽 5 处蓝色，确认都是审稿人要求相关的改动。
- [ ] 随机抽 5 处黑色改动（静默修正），确认回复信里**没有**提到它们。
- [ ] 回复信里每一处蓝色引用，都能在正文里找到对应的蓝色原文。
- [ ] 正文里每一处蓝色，都能在回复信里找到对应的说明。
- [ ] 没有红色、没有黄色高亮、没有删除线。
- [ ] 编译 0 error。

> 最后一条：**蓝色是给审稿人看的导航，不是给作者看的备忘录。** 如果一处蓝色让审稿人想问「这跟我的意见有什么关系？」，就说明不该标。
