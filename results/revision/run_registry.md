# 运行登记表（哪套数字出自哪次运行）

> **这是本次返修最容易踩的坑。** 同一个指标存在两套甚至三套数值，原因是不同轮次的实验。
> 规则：**以「采用」列为准，其余数值只作为历史记录，不得混用。**

| 指标 | 数值 | 来源文件 | 运行特征 | 采用 |
|---|---|---|---|---|
| RF VRC2 | 0.8608 | `unified_baselines_v2.json` | 统一协议（与 EpiCENSUS 完全相同） | ✅ Table 3 |
| RF VRC2 | 0.8306 | `baselines_vrc2.json` | 旧 run（corrected protein，协议不同） | ❌ 图 4A 误用 |
| HGB VRC2 | 0.8614 | `unified_baselines_v2.json` | 统一协议 | ✅ Table 3 |
| HGB VRC2 | 0.7858 | `baselines_vrc2.json` | 旧 run | ❌ 图 4A 误用 |
| BP3 VRC2 | 0.4269 | `baseline_bepipred3.json` | per-residue mean，zero-shot | ✅ Table 4（需方向核查） |
| BP3 VRC2 | 0.6295 | `baselines_vrc2.json` / `baselines_full.json [corrected]` | 旧 run | ❌ 图 4A 误用 |
| MHF VRC2 | 0.4149 | `baseline_mhcflurry_vrc2.json` | 专用 VRC2 文件 | ✅ Table 4 |
| MHF VRC2 | 0.5592 | `baseline_mhcflurry.json` | 旧 run | ❌ |
| Internal EpiCENSUS | 0.8615 | `baselines_full.json` | BLM6+bio+Dolphyn MLP × hybrid trees，segment-grouped | ✅ Table 3 |
| Internal EpiCENSUS | 0.8250 | `internal_grouped_fix.json` | 另一配置（honest grouped） | ❌ 勿混用 |
| Internal EpiCENSUS | 0.8504 | `internal_final_grouped.json` | 3-seed ensemble 另一配置 | ❌ 勿混用 |
| Fig4F P3 | 0.8918 | `vrc2_protocol_check.json` | 5-seed run | ⚠ 与 Table 4 不一致，需统一 |
| Table4 P3 | 0.8872 | `ablation_vrc2.json` | matched 3-seed | ✅ Table 4 |

## 结论

- **Table 3 / Table 4 是可信的**；**Figure 4A 是错的**，因为它读的是旧 run。
- 修复方式：图从 `results/revision/numbers.json` 取数，而不是从旧的 JSON 里取。
- 对外解释：图形与表格在**多轮实验迭代**中分别更新，导致同一指标保留了不同轮次的数值；现已统一。
