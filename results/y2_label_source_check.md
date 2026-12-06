# y2 标签来源双候选验证（gpu-filler, 2026-09-10）

任务：对 `y2_calibration` 模块标签来源双候选各算正类率+样本量+与 split 键交集完整性；
验证锚点 y2_public 正类率 ≈0.409%。解释器 `PGPR-PHYTOSHIELD`，零下载，全部本盘重算。

## 结论先行（TL;DR）

1. **双候选都是 reactivity_binary 标签（≈34.4% 正类），二者都不是 0.409% 的 y2_public 本体。**
2. 两候选并非逐位一致：**恰有 1 行 binary 分歧**（Zenodo v2 与 repo 时代的版本偏移），reactivity 最大差 5.78。
3. split 键覆盖：两候选对四份 frozen id list 均 **100% 覆盖**（test/train 直接精确匹配，wildtype_test 经数字前缀 18/18）。
4. **首选推荐：候选② repo `peds_labels_15mer.csv`**（split_locks.json 的 source.labels 即指向它，构造上与 split 锁同源对齐；sha256 已钉）。候选① hfc 派生仅作交叉核对。
5. **P0 缺口上报 chief：0.409% y2_public（MOESM7 public_epitope_2015 文献布尔）源文件不在 C 盘重建中**——B3 0.8232 / stack 0.82808 / Y2 0.0851/0.0883 全部 clf 锚点挂在 y2_public 上，当前磁盘无法重建该标签。需 chief 定夺（恢复下载权限取 MOESM7，或改锚点口径）。

## 候选定义

| 候选 | 来源 | 推导逻辑 |
|---|---|---|
| ① hfc 派生 | `data/raw/hfc_pubEpitopes.csv`（Zenodo 10448728 v2，md5 已验 439afa38…） | 复刻 repo notebook `dolphyn_epitope_prediction.ipynb` cell 9：`reactivity = row.sum()`；`reactivity_binary = 1 if sum(row>0) > 1 else 0`；筛选索引含 `_15mer` |
| ② repo 直用 | `data/raw/Dolphyn-src/Dolphyn-main/dolphyn/trainingdata/peds_labels_15mer.csv`（`split_locks.json → source.labels` 指向，sha256 7042a2c0… 钉定） | Dolphyn 作者随库发布 |

## 核心指标

| 指标 | ① hfc 派生（v2） | ② repo csv |
|---|---|---|
| 样本量 n | 3,456 | 3,456 |
| 正类数 | 1,189 | 1,190 |
| 正类率 | **34.40%** | **34.43%** |
| 索引重复 | 0 | 0 |
| hfc 全表行数（含 20/25/…mer） | 46,070 | — |

**对拍锚点：0.409% ⟺ 34.4%，双候选均不命中（差 ~84 倍）。**

## 两候选一致性（版本偏移审计）

- 键空间：交集 3,456，互斥 0/0（完全同键）。
- reactivity 逐行差：max absdiff = **5.78**（Top-5 见下）。
- binary 分歧：**恰 1 行**——
  `3785_15mer_start_41_GGGGSLATEKSVVAESKQVS`：v2 派生 =（1 个响应样本，reactivity 5.01）→ 0；repo csv = 1（reactivity 10.15）。
  即 repo csv 由旧版 Zenodo 数据派生（该行旧版 ≥2 响应样本）；v2 数据修订后跌破阈值。
- Top reactivity 分歧 5 例：`89041_…` 0.0 vs 5.78；`26170_…_Cterm_…` 31.97 vs 37.36；`3785_…` 5.01 vs 10.15；`67524_…` 3361.35 vs 3366.45；`65485_…` 13.24 vs 18.24。

## split 键交集完整性（frozen_id_lists，`results/split_locks.json`）

| id list | n | ①覆盖 | ②覆盖 | ②正类数 | ②正类率 |
|---|---|---|---|---|---|
| test_row_ids | 176 | 176/176（直接） | 176/176（直接） | 54 | 30.68% |
| train_row_ids_full | 3,280 | 3,280/3,280 | 3,280/3,280 | 1,136 | 34.63%（①为 1,135） |
| train_row_ids_balanced | 2,272 | 2,272/2,272 | 2,272/2,272 | **1,136 = 恰半** | 50.00%（balance_DS 语义实证） |
| wildtype_test_ids | 18 | 18/18（数字前缀） | 18/18（数字前缀） | 6 | 33.33% |

（前缀匹配语义：wildtype_test_ids 为纯数字 rowid，与 label 键 `"{rowid}_15mer_start_{n}_{seq}"` 前缀对接。）

## 0.409% 锚点排查（为何两候选都不可能命中）

- 响应样本数分布（439 样本列，3,456 行 15mer）：中位数 0，p90=48，p99=294，max=433。
- 阈值扫描（`sum(row>0) > c`）：c=1 → 1,190 正；c=300 → 34；c=361 → 14（rate 0.405%，数值接近但 c=361/439 为无文献依据的任意截断）；c=433 → 0。**不存在自然/publication-grade 的阈值定义落在 0.409%。**
- repo 全库 grep：无 `public_epitope` 布尔列；"Public Epitope Dataset" 即 hfc 数据集本身（命名巧合）。
- 补充材料盘点：`dolphyn_suppl/` 仅 MOESM1-3（PDF）+ MOESM4（图源数据 zip，Fig1-5/SFigS2-5 CSV），均无 public_epitope_2015 列。
- 记忆台账（2026-09-08 19:00 裁决）：`y2_public 本体 = MOESM7 public_epitope_2015 文献布尔标注（非阈值标签）`——该 MOESM7 文件属 D 时代资产，随盘失，未在 C 重建数据清单内。

## 推荐与待决

**推荐（标签源 = 候选②）**：y1 侧（Dolphyn parity 的 reactivity_binary，供 peds_rf/peds_mlp/plm_cells 与 B0 格）一律用 ② repo csv——split 锁同源、sha256 钉定、Dolphyn 原口径；① 留作版本偏移的交叉核对证据（1 行 binary 分歧 + maxdiff 5.78 已入档）。label npz 构建时须携带候选标识与 sha256，写入 results/ 审计。

**待 chief 定夺（P0）**：y2_public（0.409%）源文件缺失。三选项：
- A. 恢复一次定向下载（MOESM7 / PEDS 源论文补充表），哈希钉定；
- B. 从记忆台账重建 y2_public 肽 ID 清单（若台账含 14 正类 ID 则可零下载重建，但需逐条溯源审计）；
- C. clf 锚点（B3 0.8232 / stack 0.82808 / Y2 0.0851/0.0883）暂挂，先跑 y1 侧全链（Dolphyn parity + 回归族锚点 zca 0.598/0.580 不依赖 y2_public）。

—— gpu-filler，证据脚本与中间 JSON 在 C:/Windows/Temp/y2_*.py|json，本文件为唯一权威汇总。
