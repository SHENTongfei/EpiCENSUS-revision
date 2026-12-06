# 统计协议（审稿人要求的检验怎么做）

> 适用：R1-3（P3 vs scratch）、R2-2（配对显著性）、R2-1（分组评测）、R2-4（EF 端点）。
> 原则：**先声明检验，再看结果；不显著就如实写。**

---

## 1. 分组交叉验证

### 1.1 内部（已有，不要动）
- segment-grouped 5-fold，按 `segment` 分组，确保同一蛋白片段的 alanine-scan 变体不跨折。
- 这是稿件的正确做法，审稿人明确认可。

### 1.2 外部（本次新增）
```python
from sklearn.model_selection import GroupShuffleSplit

gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
calib_idx, held_idx = next(gss.split(X, y, groups=cluster_ids))

assert len(set(cluster_ids[calib_idx]) & set(cluster_ids[held_idx])) == 0
```

- `groups`：VRC2 用 90% identity 聚类 id（主）/ `gene`（敏感性）；MyImm 用 90% identity 聚类 id。
- 保持 20% calibration / 80% held-out 的比例不变，只改分组方式。
- **必须断言**两组 cluster 无交集。

### 1.3 报告格式
```
Table: External performance under random vs antigen-grouped splits
Model | VRC2 random | VRC2 grouped | Δ | MyImm random | MyImm grouped | Δ
```

---

## 2. DeLong 检验（相关 ROC 比较）

用于同一批样本上两个模型的 AUC 差异。

```python
# 推荐用现成实现，避免手写协方差出错
# pip install delong 或 复制 Sun & Xu (2014) 实现
from delong import delong_roc_test
p = delong_roc_test(y_true, score_a, score_b)   # 返回 p 值
```

要点：
- 必须用**同一 held-out 样本集**；
- 两个分数必须来自同一批样本（不能一个用子集）；
- 报告 `AUC_a - AUC_b`、`95% CI`、`p`。

---

## 3. 配对 Bootstrap（主检验）

DeLong 假设较强；bootstrap 更稳健，建议**两个都报**。

```python
import numpy as np
from sklearn.metrics import roc_auc_score

def paired_bootstrap(y, score_a, score_b, n_boot=2000, seed=42):
    rng = np.random.RandomState(seed)
    n = len(y)
    deltas = []
    for _ in range(n_boot):
        idx = rng.randint(0, n, n)
        if len(np.unique(y[idx])) < 2:
            continue
        deltas.append(roc_auc_score(y[idx], score_a[idx]) -
                      roc_auc_score(y[idx], score_b[idx]))
    deltas = np.asarray(deltas)
    return {
        "delta_mean": float(deltas.mean()),
        "ci_low": float(np.percentile(deltas, 2.5)),
        "ci_high": float(np.percentile(deltas, 97.5)),
        "p_two_sided": float(2 * min((deltas <= 0).mean(), (deltas >= 0).mean())),
        "n_boot": len(deltas),
    }
```

要点：
- **按样本重采样**（paired），不是分别重采样两个模型；
- 每次重采样后检查两类都在；
- 报 `n_boot` 实际有效次数；
- 若 p 值卡在 0，报告 `p < 2/2000 = 0.001`，不要写 `p = 0`。

---

## 4. 多重比较

同一张表里做了 ≥5 个比较时，加 Benjamini–Hochberg：

```python
from statsmodels.stats.multitest import multipletests
rej, p_adj, _, _ = multipletests(pvals, method="fdr_bh")
```

报告原始 p 与校正后 q 两列。

---

## 5. P3 vs scratch 的特殊处理

### 5.1 配对结构
P3 与 scratch 是**同 seed、同数据、同划分**的两个协议，必须按 seed 配对：

```
seed 0: P3 = a0, scratch = b0
seed 1: P3 = a1, scratch = b1
seed 2: P3 = a2, scratch = b2
Δ_seed = a_i - b_i
```

报告：
- 每个 seed 的 Δ（3 个值）
- Δ 的均值与范围
- 样本级 paired bootstrap（把 seed 的预测平均后，在样本维度重采样）

### 5.2 若只有 3 seeds
- 不要做 t 检验（n=3 功效太低）。
- 用样本级 bootstrap（样本量是几千，不是 3）。
- 明确写「3 seeds; seed-level variation reported」。

---

## 6. 校准比例扫描

| 比例 | 用途 |
|---|---|
| 10% | 小样本场景（卖点） |
| 20% | 主结果（与现有表一致） |
| 30% | 稳健性 |
| 40% | 上界参考 |

每个比例 3 seeds；报告 mean ± s.d.；画折线图进补充材料。

**解释规则**：
- 若 P3 优势随比例上升而消失 → 说明 P3 的价值在**小样本校准**，这正是卖点；
- 若各比例都无差异 → 说明 P3 的价值在**免重训**，不是绝对性能。

---

## 7. EF@10 的定义与上限

### 7.1 定义
```
B_i = 1[Y_i ≥ Q_0.80(Y)]      (PEDS, MyImm)
B_i = 1[Y_i ≥ 0.01]           (VRC2)

EF@K = (1/|TopK|) Σ_{i∈TopK} B_i
       ─────────────────────────
       (1/n) Σ_i B_i
```

### 7.2 上限
设阳性率 `π = mean(B)`，top K% 最多全部为阳性：

```
EF@K ≤ min(1, 1/K) / π
```

- top-quintile（π=0.20），K=10% → 上限 = 0.10/0.20 = **5.0**
- VRC2（π≈0.31），K=10% → 上限 = 1.0/0.31 ≈ **3.2**
- MyImm（π=0.20）→ 上限 **5.0**

> 所以旧表里的 5.46（VRC2）与 5.50（PEDS）**都超过上限**，必须重算。

### 7.3 断言
```python
pi = y_bin.mean()
upper = min(1.0, 1.0/K) / pi
assert ef <= upper + 1e-9, f"EF={ef} exceeds bound {upper}"
```

---

## 8. 报告规范

- 所有 p 值保留 3 位有效数字；`p < 0.001` 统一写法。
- 所有 CI 写 `[low, high]`，注明置信水平。
- 所有 n 写清楚（held-out 样本数，不是总数）。
- 不显著的结果必须出现在正文或补充材料，不能只报显著的。

---

## 9. 统计段落写作模板（Methods）

> "Differences in AUROC between models were assessed on the same held-out peptides using the DeLong test for correlated ROC curves and a paired bootstrap with 2,000 resamples; we report the difference, its 95% percentile interval and the two-sided p value. For comparisons involving more than five simultaneous tests, p values were additionally adjusted with the Benjamini–Hochberg procedure. External splits were generated with GroupShuffleSplit using antigen clusters (90% sequence identity) as groups, with a fixed 20%/80% calibration/held-out ratio; the absence of cluster overlap between the two parts was asserted programmatically. Enrichment factors were computed against the same binary endpoint used for AUROC and MCC, and all values were checked against the analytic bound EF ≤ min(1, 1/K)/π."
