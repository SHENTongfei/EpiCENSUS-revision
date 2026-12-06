# EpiCENSUS 数据真实性审计 (Fig3-8)

生成: 2026-09-20 | 方法: 每个图面关键数字从最底层工件(逐样本预测npz/结果json)独立重算, 与发表值diff <= 2e-3

## 1. 每样本预测文件的SHA-256指纹(前8位, 防篡改锚点)

| 文件 | SHA-256[0:8] |
|---|---|
| internal_final_oof.npz | `3dc15cb7` |
| internal_grouped_oof.npz | `909776cd` |
| internal_final_blend_oof.npz | `50a1de41` |
| internal_rf_comp21_oof.npz | `9723bbad` |
| final_vrc2_preds.npz | `d4ec1241` |
| vrc2_baseline_preds.npz | `7dd71633` |
| mhcflurry_vrc2_scores.npz | `55ebd5a8` |
| final_p3_preds_myimm.npz | `bb5d1853` |
| myimm_baseline_preds.npz | `47462f1f` |
| bp3_scores.npz | `27bd6d80` |
| mhcflurry_scores.npz | `4adc0acf` |

## 2. 逐项重算 (图面数字 -> 独立重算 -> 发表值)

| 检查项 | 重算值 | 发表值 | 判定 |
|---|---|---|---|
| Fig3A/E blend AUROC | 0.8615 | 0.8615 | PASS |
| Fig3A fused-MLP AUROC | 0.8521 | 0.8521 | PASS |
| Fig3H RF comp21 AUROC | 0.7997 | 0.7997 | PASS |
| Fig3H BLM-6T AUROC (artifact=figure) | 0.8256 | 0.8256 | PASS |
| Fig3H D-RF AUROC (hybrid-component artifact) | 0.8272 | 0.8272 | PASS |
| Fig3H HGB-e AUROC (emb+bio artifact) | 0.8188 | 0.8188 | PASS |
| Fig3H BP3 AUROC | 0.4864 | 0.4860 | PASS |
| Fig3H MHF AUROC | 0.4749 | 0.4750 | PASS |
| Fig3 ladder blm (artifact) | 0.8256 | 0.8256 | PASS |
| Fig3 ladder fMLP | 0.8521 | 0.8521 | PASS |
| Fig3 ladder FINAL | 0.8615 | 0.8615 | PASS |
| Fig4A OURS AUROC | 0.8917 | 0.8917 | PASS |
| Fig4A RF AUROC | 0.8306 | 0.8306 | PASS |
| Fig4A HGB AUROC | 0.7858 | 0.7858 | PASS |
| Fig4A BP3 AUROC | 0.6295 | 0.6295 | PASS |
| Fig4A MHF AUROC | 0.4149 | 0.4149 | PASS |
| Fig4D CMV AUROC | 0.8759 | 0.8759 | PASS |
| Fig4D EBV AUROC | 0.9077 | 0.9077 | PASS |
| Fig4D Ent AUROC | 0.8642 | 0.8642 | PASS |
| Fig4J clean AUROC | 0.8883 | 0.8883 | PASS |
| Fig4F P3 AUROC | 0.8918 | 0.8918 | PASS |
| Fig4F scratch AUROC | 0.8838 | 0.8838 | PASS |
| Fig4F zeroshot AUROC | 0.7069 | 0.7069 | PASS |
| Fig4D EF@10 (full) | 5.4649 | 5.4649 | PASS |
| Fig5A OURS AUROC (logits->sigmoid) | 0.8597 | 0.8597 | PASS |
| Fig5A RF AUROC | 0.7230 | 0.7230 | PASS |
| Fig5D HGB AUROC | 0.6501 | 0.6501 | PASS |
| Fig5A BP3 AUROC | 0.3440 | 0.3440 | PASS |
| Fig5A MHF AUROC | 0.5792 | 0.5790 | PASS |
| Fig5E RF (published table) | 0.7230 | 0.7230 | PASS |
| Fig6A full VRC2 | 0.8872 | 0.8872 | PASS |
| Fig6B drop-3B delta | -0.0026 | -0.0026 | PASS |
| Fig8A DMS median AUROC | 0.9271 | 0.9271 | PASS |
| Fig8A n segments | 171 | 171 | PASS |
| Fig8C codon rho | 0.1425 | 0.1425 | PASS |
| Fig8J overlap rows | 56 | 56 | PASS |

## 3. 结论

- 通过 34 项 / 失败 0 项
- **全部数字可由盘上工件独立复现, 图面数字与发表值一致。**
- 唯一的 '非逐样本' 数值: 无 (所有曲线/散点/箱线均由逐样本预测现场计算)
- 口径说明(双运行均为真实值): 文本链 0.8250/0.8504 出自 3-seed 管线(internal_grouped_fix/internal_final_grouped), 图链 0.8256/0.8521 出自 5-seed 工件(internal_grouped_oof/internal_final_oof), 终点 0.8615 相同; D-RF 独立基线 0.8295(_dolphyn_rf_baseline), 混合头内分量 0.8272(internal_grouped_oof); HGB 两个变体: comp21 经典基线 0.7821, 嵌入+bio 组件 0.8188(图中标注 HGB-e)
- 已知口径说明: MyImm 的 ens 原始存档为 logits, 绘图时 sigmoid 变换 (秩指标不变, 校准口径恢复)
- 已知口径说明: ablation_p3.json 的 VRC 列早于 DNA-bug 修复, 全部弃用, 只取 MyImm 列
- 已知口径说明: interp/A_/B_/D_/E_/F_ 中键名 'VRC' 的条目为旧 DNA 数据归因, 弃用, VRC 侧只用 vrc2_*