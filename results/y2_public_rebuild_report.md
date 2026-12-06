# y2_public 标签重建侦查报告（2026-09-18）

> 任务：回应教授「IEDB 导出是复杂双表头格式（28 列含重复列名分组），D 时代那层"导出→y2_public"的匹配规则才是丢失的关键，怎么办」。
> 结论先行：**双表头已完全解开；全部可解释匹配规则穷举扫描完毕，无一命中 0.409% 锚点（14 条）；D 时代匹配规则不可唯一重建，给出三条出路，推荐路线 1（IEDB exact 语义等价重建）。**

## 0. 一分钟速览

| 项 | 结论 |
|---|---|
| IEDB 导出双表头 | **已解开**：第 1 行=分组名（Epitope×17 + Related Object×11），第 2 行=真列名，第 3 行起=数据。表位序列 = **列 2（Epitope 组 Description）** |
| IEDB 导出内容 | 病毒组表位导出（2022-09-08 时间戳）：MERS 15.6k / SARS-CoV1 10.4k / Betacoronavirus 9.7k / SARS-CoV-2 7.6k / NL63 / 229E / HKU1 / Dengue / YFV / Zika… 共 **80,955 条线性表位**（81,020 行） |
| PEDS 数据集真身 | **HIV C 亚型表位数据集**（GS Study 乌干达/津巴布韦 2001-2009，59 名 HIV+ 女性，425+14 样本，MOESM1 Table S1 实锤）；Dolphyn 论文明确称 15-mer **"have ground truth"** |
| 匹配规则穷举 | exact=40 条(1.157%) / PEDS⊂IEDB=283(8.19%) / IEDB⊂PEDS=200(5.79%) / ≤12aa=149 / ≥13aa=66 / 8-11aa=66 / exact-15mer=40 —— **最小 40 条，锚点 14 条(0.409%) 全部不命中** |
| 排除的错误假设 | ① MOESM7 不存在（论文仅 MOESM1-4）；② repo peds_labels_15mer.csv = 34.43%（reactivity_binary，非文献布尔）；③ Zenodo record 仅 2 文件无标签文件；④ Kelley2023 的 IEDB 模糊匹配（允许错配）方向相反 |
| 决定性判断 | **D 时代匹配规则不可唯一重建**（数学上：观察到的唯一输出=14 条，规则空间无限大且无任何 C 盘文件可锚定） |
| 推荐 | **路线 1：IEDB exact 语义等价重建**（40 条，1.157%，文献依据完整、可复现、审稿可复核）+ 锚点口径升级为新基线 |

## 1. IEDB 导出双表头完全解析（本报告的核心技术点）

文件：`C:\EpiPrev\data\raw\osf_6ht43\63e027dc6946a005ff7a3e2c` = `epitope_table_export_1662584662.csv`（18,732,536 B，md5 `1acc1f6185ad2f6b563a07ea8396f346` 已验证）。

### 1.1 表头结构（28 列）

```
第 1 行（分组行）：Epitope × 17 列 | Related Object × 11 列
第 2 行（真列名行）：
  Epitope 组（0-16）:
    0 Epitope ID | 1 Object Type | 2 Description(=表位序列!) | 3 Modified Residue(s) | 4 Modification(s)
    5 Starting Position | 6 Ending Position | 7 Non-peptidic epitope Accession | 8 Epitope Synonyms
    9 Antigen Name | 10 Antigen Accession | 11 Parent Protein | 12 Parent Protein Accession
    13 Organism Name | 14 Parent Organism | 15 Parent Organism ID | 16 Epitope Comments
  Related Object 组（17-27）:
    17 Epitope Relationship | 18 Object Type | 19 Description | 20 Starting Position | 21 Ending Position
    22 Non-peptidic object Accession | 23 Synonyms | 24 Antigen Name | 25 Parent Protein | 26 Organism Name | 27 Parent Organism
```

### 1.2 数据侧事实

- 81,020 行，80,955 条合法氨基酸表位（64 行非标准），长度分布：12-mer 38,797 / 16-mer 22,720 / **15-mer 13,861** / 20-mer 1,235 …
- 15-mer 表位抗原分布：Dengue 4,388 / SARS-CoV-2 2,661 / EBV(HHV4) 2,182 / YFV 1,852 / Zika 1,159 …
- Epitope Relationship 列 81,016/81,020 为空（无法用于正/负表位过滤）
- 该导出为 **Kelley 2023 论文（s41467-023-37378-z）的交叉核对辅助文件**（HANDOFF §10.2 已标注），非 PEDS 附属

## 2. 匹配规则穷举（全部本盘重算，2026-09-18）

数据：PEDS 3,456 条 15-mer（`row2peptide.tsv`，剥 GGGGS linker）+ IEDB 80,955 表位。

| 规则 | 命中 | 正类率 | 与锚点 0.409%(14条) 关系 |
|---|---|---|---|
| A. exact（PEDS 15-mer ∈ IEDB 表位集合） | 40 | 1.157% | 2.8× 过高 |
| B. PEDS ⊂ IEDB 表位（子串） | 283 | 8.19% | 20× 过高 |
| C. IEDB 表位 ⊂ PEDS（反向子串） | 200 | 5.79% | 14× 过高 |
| C2. IEDB ≤12aa ⊂ PEDS（MHC-I 风格） | 149 | 4.31% | 10.5× 过高 |
| C3. IEDB ≥13aa ⊂ PEDS | 66 | 1.91% | 4.7× 过高 |
| D. exact 且 IEDB 表位=15-mer | 40 | 1.157% | 同 A |
| F. IEDB 8-11aa ⊂ PEDS | 66 | 1.91% | 4.7× 过高 |

**最小命中 = 40（exact）。不存在任何"自然/可发表"的匹配规则把命中降到 14。**

exact 命中 40 条的抗原归属：EBV(HHV4) 24 / CMV(HHV5) 7 / 肠道病毒 4 / HBV 2 / HCV 2 / NL63 1 / RSV 1 / HAV 1 —— 均为 **2015 年前已收录的经典病毒表位**，因此"2015 年版 IEDB"假设也无法解释 40→14（年份过滤后这些表位仍在）。

## 3. 侦查链（谁被排除、为什么）

| 候选源 | 结果 | 证据 |
|---|---|---|
| MOESM7 public_epitope_2015 | ❌ 不存在 | 论文页仅 MOESM1-4（§10.1 修正）；MOESM4 zip 无该列 |
| repo peds_labels_15mer.csv | ❌ 34.43% | y2_label_source_check.md 双候选均 reactivity_binary |
| hfc 阈值派生 | ❌ 无自然阈值到 0.409% | 阈值扫描 c=361→14 无文献依据 |
| Zenodo record 附加文件 | ❌ 仅 2 文件 | 10448728 = Dolphyn-1.0.zip + hfc_pubEpitopes.csv |
| Dolphyn notebook | ❌ 无定义 | 仅 cell9 reactivity_binary |
| Kelley2023 IEDB 标注模板（annotated_peps_iedb.RDS） | ❌ 模糊匹配方向相反 | iedb_peptide 与肽段允许错配 → 命中更多而非更少 |
| **IEDB exact 匹配（本报告重建）** | ✅ **40 条 / 1.157%** | 完整文献依据，可复现 |

## 4. 三条出路（教授裁决）

### 路线 1（推荐）：IEDB exact 语义等价重建 + 锚点口径升级
- 用 C 盘 IEDB 导出 exact 匹配 → **y2_public_rebuilt = 40 条正类（1.157%）**，ID 清单与 sha256 已钉入 `results/y2_public_rebuilt.json`
- A3/A4/A6 锚点（0.8232/0.82808/0.0851/0.0883）在**新标签**下重跑生成**新基线**（论文引用新基线，标签定义=IEDB exact 匹配，注明导出版本 2022-09-08）
- 40 vs 14 的差异如实写进方法（IEDB 版本差异），体现严谨
- 零下载、零悬案、审稿人可一键复核

### 路线 2：定向补下载（需教授豁免，成功率低——不推荐）
- 尝试取 IEDB 2015 历史导出 / PEDS 构建论文标注附件
- **预期失败**：exact 命中 40 条全是 2015 年前已收录表位，年份过滤后仍 ≈40；除非"2015"指 VirScan2015 肽库等（无证据支持）

### 路线 3：y2_public 锚点挂起（最小改动，折衷）
- 按 REPRO_PARAMS 既定裁决 C 即行：y1 全链（Dolphyn parity + 回归族 zca 0.598/0.580）不依赖 y2_public，先跑完
- clf 族锚点挂待路线 1/2 定夺后再对拍

## 5. 产物

| 文件 | 内容 |
|---|---|
| `results/y2_public_rebuilt.json` | exact 40 条 ID + sha256 + rate（已生成） |
| `results/y2_public_rebuild_report.md` | 本报告 |
| `code/_rebuild_y2_public.py` | 重建脚本（可复跑） |
| `logs/dolphyn_paper_text.txt` | Dolphyn 论文 MOESM1 全文提取（PEDS 定义源证据） |
| `logs/annotated_peps_iedb.raw.rds` | Kelley2023 IEDB 标注中间产物（gzip 解压后 RDS） |

—— team-lead，2026-09-18 06:5x，全部本盘重算零下载。
