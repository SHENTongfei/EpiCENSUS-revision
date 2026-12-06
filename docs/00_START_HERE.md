# 给接手者的一页纸说明

> **阅读顺序**：`README.md` §一（1→2→3→4→5→6→7）。
> **六步操作**：`docs/12_modification_workflow.md`（命令级，含改哪里、怎么标蓝）。
> 本页只讲三件事：代码有问题、数字要改、图要重画。

你好，这份材料是 EpiCENSUS（Frontiers in Immunology，稿件 2009787）大修的全部工作底稿。
作者已经把所有能给的都放进来了：代码、原始数据、中间数据、成品图、投稿版 LaTeX、审稿意见原文。
**下面三件事请先记住，再开始动手。**

---

## 一、代码是有问题的

| 问题 | 具体 |
|---|---|
| **Fig3–Fig8 的绘图脚本不存在** | 全仓库只有 1 个 `savefig`，还是个调试脚本。图是成品 PNG，没有源脚本。 |
| **现有脚本路径写死在作者的电脑上** | 大量 `C:/EpiPrev/...`，需先跑 `python scripts/rewrite_paths.py --root .` |
| **有一个脚本读的是已隔离的数据** | `code/_final_p3.py` 读取 `vrc_immunoprev_train.npz`，该文件已被 DNA 污染隔离（`.QUARANTINED_DNA`）。**VRC2 请用 `code/_final_vrc2.py`**。 |
| **同一指标存在多套数值** | 不同实验轮次留下的，见 `results/revision/run_registry.md`。不要混用。 |

> 所以：**不要试图「修一下旧脚本就能跑」**。统计与绘图要按 `docs/05`、`docs/06` 重写。

---

## 二、数字是要改的

完整清单：`results/revision/numbers_reconciliation.md`（22 条）。
唯一数字源：`results/revision/numbers.json`。

**最要紧的三个错（Fig4A）**：

| 位置 | 图里写的（错） | 应该改成 |
|---|---|---|
| RandomForest | 0.831 | **0.8608** |
| HistGradBoost | 0.786 | **0.8614** |
| BepiPred-3.0 | 0.629 | **0.4269** |

**另外两个必改**：
- Table 2 的 EF@10 = 5.50 / 4.82 是**手工估值**，不是算出来的；top-quintile 端点下数学上限是 **5.0**，必须重算。
- Abstract 的 "5.5-fold" 必须跟着改。

---

## 三、图和子图的对应问题

完整清单：`docs/11_figure_issue_matrix.md`（逐面板）。

摘要：
- **Fig1 / Fig2**：整图重画（AI 感、250 ppi、emoji 图标）。
- **Fig3**：面板 E 在 F 右边（顺序错）；图注写 A–L 但只有 A–J；I/J 图注与实际内容不符；Dolphyn-RF 0.827 → 0.8295。
- **Fig4**：A 面板三个值错（见上）；F 面板的 0.8673/0.8838/0.8918 与 Table 4 的 0.8654/0.8832/0.8872 口径不一致，二选一。
- **Fig5–Fig8**：主要是字号、面板字母、数值对账。

---

## 四、怎么改（颜色规则，一句话）

> **审稿人指出来的改动 → 标蓝；我们自己发现的 → 直接改，保持黑色，不要在回复信里提。**

细则：`docs/03_color_coding_guide.md`。
回复信模板：`docs/04_response_letter_template.md`（已清空内容，只留结构）。
逐条策略：`docs/02_response_strategy.md`。

---

## 五、建议的开工顺序

1. `bash scripts/fetch_release_assets.sh` 拉大文件
2. `python scripts/rewrite_paths.py --root .`
3. `python code/revision/build_numbers.py`（确认 numbers.json 能重建）
4. 按 `docs/05_experiment_todo.md` 做 E1（外部分组）→ E2（显著性）→ E3（校准扫描）→ E4（EF 重算）
5. 按 `docs/06` 重画图
6. 按 `docs/02` 写回复信
7. 按 `docs/09` 逐项检查后提交

---

## 六、一个必须先问作者的问题

MyImm 在稿件里写成「infant cohort」，但数据仓库（OSF 6ht43）与所引论文（Kelley et al. 2023）**都无法支持这个描述**。
这是审稿人 2 的第 3 条意见，也是**唯一需要作者拍板**的阻断项。
细节与三条处置路径：`docs/08_provenance_and_ethics.md`。

**在作者答复前，不要在任何地方承诺「infant cohort」。**

---

## 七、不要做的事

- ❌ 不要改 `manuscript/submitted/`（那是投稿原件）
- ❌ 不要手敲任何数字进图或表
- ❌ 不要把旧 run 的数字和新 run 的数字混在一张表里
- ❌ 不要在回复信里提审稿人没问的问题
- ❌ 不要用「mistake / error / apologize」这类词解释数值不一致

---

有疑问先看 `HANDOFF.md`（总交接）和 `docs/` 下的对应文档，再问作者。
