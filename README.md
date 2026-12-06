# EpiCENSUS — Frontiers Major Revision Workspace

**Manuscript ID:** 2009787 · **Journal:** Frontiers in Immunology — T Cell Biology
**Decision:** Major revision（两位审稿人）· Interactive review 已开启
**这个仓库是：** 给接手合作者的完整返修工作区（代码 + 原始数据 + 中间数据 + 投稿 LaTeX + 回复信模板 + 操作说明）

---

## 一、先读哪个、后读哪个（按这个顺序，约 40 分钟）

| 顺序 | 文件 | 读多久 | 读完你会知道 |
|---|---|---|---|
| **1** | `README.md`（本页） | 5 min | 仓库结构、怎么开工、什么不能碰 |
| **2** | `docs/00_START_HERE.md` | 5 min | 三句话结论：代码有问题、数字要改、图要重画 |
| **3** | `HANDOFF.md` §0 + §0.5 + §5 + §11 | 10 min | 项目状态、22 条数字对账、变更纪律 |
| **4** | `results/revision/numbers_reconciliation.md` | 5 min | **哪些数字错了、正确值是多少、错在哪** |
| **5** | `docs/11_figure_issue_matrix.md` | 5 min | **哪张图的哪个子图有问题、怎么改** |
| **6** | `docs/02_response_strategy.md` | 10 min | 每条审稿意见怎么回、用什么证据 |
| **7** | `docs/03_color_coding_guide.md` | 5 min | **哪些改动要标蓝、哪些绝对不标** |

### 读完 1–7 之后，按你的角色深入

| 你负责 | 接着读 |
|---|---|
| 数据与统计 | `docs/05_experiment_todo.md` → `docs/07_statistics_protocol.md` |
| 重画图 | `docs/06_figure_redraw_spec.md` → `figure_rebuild/README.md` |
| 写回复信 / 改正文 | `docs/04_response_letter_template.md` → `docs/08_provenance_and_ethics.md` |
| 提交 | `docs/09_submission_checklist.md` |

> **只需要读一遍就能开工的最小集合：1 → 2 → 4 → 5。** 其余按需。

---

## 二、怎么改（总流程，6 步）

```
第 0 步 环境      python -m venv .venv && pip install -r requirements.txt
第 1 步 拉数据    bash scripts/fetch_release_assets.sh
第 2 步 重算数字  python code/revision/build_numbers.py
第 3 步 改正文    只改 manuscript/revised/main.tex（绝不改 submitted/）
第 4 步 重画图    按 docs/06 + docs/11，图里数字全部读 numbers.json
第 5 步 写回复    复制 docs/04 模板 → 填 → 标蓝
第 6 步 自检提交  按 docs/09 逐项打勾
```

**每一步的详细命令、输入输出、验收标准** → `docs/12_modification_workflow.md`

---

## 三、三条铁律（先记住，别等出错再翻文档）

1. **原代码有问题，不要试图“修一下就跑”。** 统计与绘图要按 `docs/05`/`docs/06` 重写。
2. **图里、表里、正文里的数字只能来自 `results/revision/numbers.json`。** 禁止手敲。
3. **只有审稿人指出来的改动才标蓝。** 我们自己发现的笔误、编号、占位符，直接改黑，回复信里不提。

> 染色细则：`docs/03_color_coding_guide.md`
> 对外解释口径（图表不一致）：`HANDOFF.md` §11.3

---

## 四、仓库结构

```
.
├── README.md                       ← 你在这里
├── HANDOFF.md                      ← 总交接（项目状态 + 对账 + 纪律）
├── docs/
│   ├── 00_START_HERE.md            ← 一页纸结论
│   ├── 01_reviewer_comments_verbatim.md
│   ├── 02_response_strategy.md     ← 逐条回复策略
│   ├── 03_color_coding_guide.md    ← 染色规范（必读）
│   ├── 04_response_letter_template.md  ← 回复信模板（已清空内容）
│   ├── 05_experiment_todo.md       ← E0–E9 可执行任务
│   ├── 06_figure_redraw_spec.md    ← 逐图重画规格
│   ├── 07_statistics_protocol.md   ← DeLong / bootstrap / 分组 CV / EF 上限
│   ├── 08_provenance_and_ethics.md ← MyImm 溯源 + 伦理声明（阻断项）
│   ├── 09_submission_checklist.md
│   ├── 10_data_manifest.md         ← 自动生成的数据清单
│   ├── 11_figure_issue_matrix.md   ← 逐面板问题清单
│   ├── 12_modification_workflow.md ← 六步操作手册（命令级）
│   └── DECISIONS.md                ← 待作者拍板事项
├── manuscript/
│   ├── submitted/                  ← 投稿原件（只读）
│   └── revised/                    ← 工作副本（已注入 \rev 染色宏）
├── code/                           ← 全部项目代码
│   └── revision/build_numbers.py   ← 唯一数字源生成器
├── figure_rebuild/
│   ├── style.py                    ← 统一图样式
│   └── original_code/              ← 原绘图相关代码（**不完整，见其 README**）
├── data/                           ← raw / processed / splits（clone 即得）
├── results/                        ← 指标、预测、对账、numbers.json
└── scripts/                        ← fetch / verify / rewrite_paths / make_manifest
```

---

## 五、数据在哪

| 层 | 位置 | 获取方式 |
|---|---|---|
| 原始数据（471 MB） | `data/raw/` | clone 即得 |
| 处理后数据 | `data/processed/`、`data/splits/` | clone 即得 |
| 结果与预测 | `results/`（47 MB） | clone 即得 |
| 大文件（14.66 GiB） | GitHub Releases `v1.0-revision` | `bash scripts/fetch_release_assets.sh` |

大文件包括：各塔嵌入（PEDS/VRC2/MyImm/VRC/HFC）、SHAP 归因、BepiPred 残基缓存（8.01 GiB，分 6 卷）、基线参考实现。

---

## 六、绝对不要做的事

- ❌ 改 `manuscript/submitted/`
- ❌ 手敲数字进 LaTeX 或图
- ❌ 把不同实验轮次的数字混在一张表（见 `results/revision/run_registry.md`）
- ❌ 用红色/黄色高亮（只用蓝色）
- ❌ 在回复信里提审稿人没问的问题
- ❌ 用 `mistake / error / apologize / misconduct` 解释数值不一致

---

## 七、当前状态

- 仓库：PUBLIC，可直接 clone / 下载 ZIP
- Release：16 个资产，14.66 GiB，逐卷字节数与本地一致
- 回复信：**模板与策略已就绪，成稿待数字重算后填写**
- 阻断项：MyImm「infant cohort」描述无法证实，需作者裁决（`docs/DECISIONS.md` D-001）
