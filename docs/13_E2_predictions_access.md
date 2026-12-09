# E2 per-sample predictions: download and usage / E2 逐样本预测文件：下载与使用

This document tells the collaborator where to download the two per-sample prediction files used
for the E2 paired significance tests (P3 vs. scratch; 1-6 tower ladder), what each field means,
and how to load them.

本文档说明合作方在哪里下载 E2 配对显著性检验所需的两个逐样本预测文件（P3 vs. scratch；1-6 塔阶梯），
各字段的含义，以及如何加载使用。

---

## 1. Download / 下载

Repository: https://github.com/SHENTongfei/EpiCENSUS-revision

| File | Raw download link (direct) | Path after `git clone` (from repo root) |
|---|---|---|
| Paired P3 vs. scratch | https://raw.githubusercontent.com/SHENTongfei/EpiCENSUS-revision/main/results/preds/e2_paired_p3_scratch.npz | `results/preds/e2_paired_p3_scratch.npz` |
| 1-6 tower ladder | https://raw.githubusercontent.com/SHENTongfei/EpiCENSUS-revision/main/results/preds/e2_tower_ladder.npz | `results/preds/e2_tower_ladder.npz` |

Either download the two links directly, or clone the repository and read the relative paths above.
Export/reproduction script: `code/export_e2_predictions.py`
(in-repo: https://github.com/SHENTongfei/EpiCENSUS-revision/blob/main/code/export_e2_predictions.py).

可直接下载上面的直链，或 clone 仓库后按表中相对路径读取。导出/复现脚本位于 `code/export_e2_predictions.py`。

---

## 2. File contents / 文件内容

Both files are `numpy.savez` archives (uncompressed `.npz`). All prediction arrays are **raw logits**
(ensemble mean of raw logits over seeds 0, 1, 2), not probabilities. `AUROC` is invariant to the
monotone sigmoid transform, so logits can be used directly with `roc_auc_score`.

两个文件都是 `numpy.savez` 归档（未压缩 `.npz`）。预测数组均为 **原始 logit**（seed 0/1/2 的原始 logit 均值），
不是概率；AUROC 对 sigmoid 单调变换不敏感，可直接送入 `roc_auc_score`。

### 2.1 `e2_paired_p3_scratch.npz`

| Key | Shape | Meaning |
|---|---|---|
| `vrc2_ids` | (5781,) | Held-out VRC2 sample IDs, `vrc2_<original row index>` |
| `vrc2_y_true` | (5781,) | Continuous VRC2 label (raw score) |
| `vrc2_y_bin` | (5781,) | Binary VRC2 label, `1` if `y_true >= 0.01` |
| `vrc2_p3` | (5781,) | Full-tower P3 logits (pretrain -> shrink+perturb -> 20% target fine-tune) |
| `vrc2_scratch` | (5781,) | Scratch baseline logits (training from random init on the same 20% target split) |
| `myimm_ids` | (12000,) | Held-out MyImm sample IDs, `myimm_<original row index>` |
| `myimm_y_true` | (12000,) | Continuous MyImm label (raw score) |
| `myimm_y_bin` | (12000,) | Binary MyImm label, top 20% by quantile of `y_true` |
| `myimm_p3` | (12000,) | Full-tower P3 logits |
| `myimm_scratch` | (12000,) | Scratch baseline logits |

`vrc2_p3` / `vrc2_scratch` and `myimm_p3` / `myimm_scratch` are paired row-by-row:
the two arrays in each pair correspond to the **same held-out samples and the same ID array**,
so they can be used directly for paired tests.

两组 `p3` / `scratch` 按行严格配对，共享同一个 ID 数组，可直接做配对检验。

### 2.2 `e2_tower_ladder.npz`

| Key | Shape | Meaning |
|---|---|---|
| `vrc2_ids`, `vrc2_y_true`, `vrc2_y_bin` | (5781,) | Same VRC2 held-out IDs / labels as above |
| `myimm_ids`, `myimm_y_true`, `myimm_y_bin` | (12000,) | Same MyImm held-out IDs / labels as above |
| `vrc2_t1` ... `vrc2_t6` | (5781,) each | P3 logits of cumulative tower sets t1..t6 |
| `myimm_t1` ... `myimm_t6` | (12000,) each | P3 logits of cumulative tower sets t1..t6 |

Cumulative tower order (`t1` is one tower, `t6` is all six):

| Index | Tower added at this step |
|---|---|
| t1 | `esm2_3B` |
| t2 | `esm2_650M` |
| t3 | `prot_t5_xl` |
| t4 | `ankh_base` |
| t5 | `esm2_35M` |
| t6 | `esm2_150M` |

`t6` is the full-tower P3 model and is numerically identical to `vrc2_p3` / `myimm_p3`
in `e2_paired_p3_scratch.npz`.

`t6` 即全塔 P3 模型，数值上与配对文件中的 `vrc2_p3` / `myimm_p3` 完全一致。

### 2.3 Sanity check values / 数值核验

AUROC computed from the uploaded files:

| Benchmark | P3 (full tower, t6) | Scratch | Ladder t1 -> t6 |
|---|---|---|---|
| VRC2 (n=5781) | 0.892026 | 0.883796 | 0.874179, 0.883891, 0.885756, 0.891168, 0.890172, 0.892026 |
| MyImm (n=12000) | 0.858478 | 0.860128 | 0.831901, 0.847550, 0.851792, 0.855537, 0.855891, 0.858478 |

Reference numbers quoted in the earlier protocol were ~0.887 (VRC2 P3) and ~0.859 (MyImm P3).
MyImm matches to 3 decimals; VRC2 P3 here is about 0.005 higher than that reference.
This is the actual value in the uploaded files and is reported as-is, not adjusted.

早期协议中引用的参考值约为 0.887（VRC2 P3）和 0.859（MyImm P3）。MyImm 与参考值三位小数一致；
此处的 VRC2 P3 比参考值高约 0.005。这是上传文件中的实际数值，如实列出，未作调整。

---

## 3. Usage example / 使用示例

Run from the repository root after cloning (paths are relative to the repo root):

在仓库根目录运行（路径均为仓库相对路径）：

```python
import numpy as np
from scipy.stats import wilcoxon
from sklearn.metrics import roc_auc_score

paired = np.load("results/preds/e2_paired_p3_scratch.npz", allow_pickle=False)
ladder = np.load("results/preds/e2_tower_ladder.npz", allow_pickle=False)

# --- E2 paired comparison: P3 vs scratch (same held-out samples) ---
for bench in ("vrc2", "myimm"):
    ids = paired[f"{bench}_ids"]
    y = paired[f"{bench}_y_bin"].astype(int)
    p3 = paired[f"{bench}_p3"]
    scratch = paired[f"{bench}_scratch"]
    assert len(ids) == len(y) == len(p3) == len(scratch)
    print(bench, "n=", len(ids),
          "AUROC(P3)=", round(roc_auc_score(y, p3), 6),
          "AUROC(scratch)=", round(roc_auc_score(y, scratch), 6))

    # IDs are identical across the two files; verify before paired tests:
    assert np.array_equal(ids, ladder[f"{bench}_ids"])

    # Example of a paired test on per-sample logit differences:
    # (use a paired bootstrap on AUROC for the paper-level statistic if preferred)
    diff = p3 - scratch
    print(bench, "median logit difference=", float(np.median(diff)))

# --- 1-6 tower ladder ---
for bench in ("vrc2", "myimm"):
    y = ladder[f"{bench}_y_bin"].astype(int)
    for k in range(1, 7):
        print(bench, f"t{k}", round(roc_auc_score(y, ladder[f"{bench}_t{k}"]), 6))
```

`code/export_e2_predictions.py` regenerates both files from the original training pipeline
(ensemble of seeds 0/1/2; P3 = HFC pretrain 250 epochs -> shrink+perturb (0.7, 0.05) ->
target 20% fine-tune 100 epochs). The script records the original execution environment;
adjust its data and output locations if rerunning in a different environment.

`code/export_e2_predictions.py` 是这两个文件的导出脚本（seed 0/1/2 集成；P3 = HFC 预训练 250 epoch
-> shrink+perturb (0.7, 0.05) -> 目标域 20% 微调 100 epoch）。脚本中记录了原始运行环境，
在其他环境复现时需要相应调整数据与输出位置。

---

## 4. Split mismatch — read before comparing with the E1 table / 与 E1 表对比前必读

> **EN:** These predictions use the **standard random 20/80 split** with a sequential
> `numpy.random.RandomState(42)` draw (VRC2: 7226 total, **5781** held out;
> MyImm: 15000 total, **12000** held out). The E1 table, in contrast, uses an
> **antigen-grouped split**, giving **5769 / 11999** held-out samples. Therefore the samples here
> are **NOT one-to-one aligned with the E1 table**. These files are valid for paired comparisons
> *within this protocol* (P3 vs. scratch, tower t1..t6), but must NOT be treated as the same
> sample set as E1. If E2 must be strictly aligned with the E1 table, the predictions need to be
> regenerated using the E1 antigen-grouped split.

> **中文：** 本批预测使用的是 **标准随机 20/80 划分**（依次用 `numpy.random.RandomState(42)`
> 抽样；VRC2 共 7226 条，held-out **5781** 条；MyImm 共 15000 条，held-out **12000** 条）。
> 而 E1 表使用的是 **按抗原分组的划分**，held-out 为 **5769 / 11999** 条。
> 因此本批文件与 E1 表的样本 **不是一一对应的**。这些文件适合做本协议内部的配对比较
> （P3 vs. scratch、t1..t6 塔阶梯），但不能当作与 E1 表相同的样本集。
> 若 E2 需要严格与 E1 表对齐，必须用 E1 的抗原分组划分重新生成预测。
