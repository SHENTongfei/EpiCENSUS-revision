# 数字对账表（自动生成）

> 左列 = 已提交版；右列 = 应改为。`保留` 表示已正确。

| ID | 位置 | 项目 | 已提交值 | 正确值 | 依据 | 动作 |
|---|---|---|---|---|---|---|
| N01 | Fig4A | RandomForest AUROC | 0.831 | 0.8608 | results/unified_baselines_v2.json:vrc2.RandomForest（旧值出自 baselines_vrc2.json） | 改图 |
| N02 | Fig4A | HistGradBoost AUROC | 0.786 | 0.8614 | results/unified_baselines_v2.json:vrc2.HistGradientBoost | 改图 |
| N03 | Fig4A | BepiPred-3.0 AUROC | 0.629 | 0.4269 | results/baseline_bepipred3.json:vrc_raw（0.6295 出自旧 run） | 改图（先做方向核查 E6） |
| N04 | Fig4A | MHCFlurry AUROC | 0.415 | 0.4149 | results/baseline_mhcflurry_vrc2.json | 保留 |
| N05 | Fig4A | EpiCENSUS AUROC | 0.892 | 0.8917 | results/final_vrc2.json:full | 保留（四舍五入） |
| N06 | Fig4F | naive pretrain | 0.8673 | 0.8654（表4口径）或 0.8673（5-seed口径） | vrc2_protocol_check.json vs ablation_vrc2.json | 统一口径后二选一 |
| N07 | Fig4F | scratch | 0.8838 | 0.8832（表4）或 0.8838（5-seed） | 同上 | 统一口径 |
| N08 | Fig4F | P3 full | 0.8918 | 0.8872（表4）或 0.8918（5-seed） | 同上 | 统一口径 |
| N09 | Fig3A | Dolphyn-RF AUROC | 0.827 | 0.8295 | results/unified_baselines_v2.json:internal.Dolphyn-RF | 改图 |
| N10 | Table2 | EF@10 Internal PEDS | 5.50 | 必须重算（上限 5.0） | 手工估值，无源文件（fix_tables_citations.py 注释自证） | 删掉重算 |
| N11 | Table2 | EF@10 Within-segment DMS | 4.82 | 必须重算（上限 5.0） | 手工估值，无源文件 | 删掉重算 |
| N12 | Table2 | EF@10 VRC2 | 5.46 | 必须重算（按平台端点） | results/final_vrc2.json:full.EF@10 = 5.4649 | 重算 + 定义端点 |
| N13 | Table2 | EF@10 MyImm | 3.66 | 3.6552（需验证端点与上限） | results/final_p3_externals.json:MyImm_ensemble.EF@10 | 校验上限 |
| N14 | Abstract | 5.5-fold | 5.5 | = 重算后的 EF@10 | N10/N12 | 全文替换 |
| N15 | Table3 | RF VRC2 | 0.8608 | 0.8608 | unified_baselines_v2 | 保留 |
| N16 | Table3 | HGB VRC2 | 0.8614 | 0.8614 | unified_baselines_v2 | 保留 |
| N17 | Table3 | HGB-emb VRC2 | 0.8898 | 0.8898 | unified_baselines_v2 | 保留 |
| N18 | Table3 | EpiCENSUS VRC2 | 0.8917 | 0.8917 | final_vrc2 | 保留 |
| N19 | Table4 | Full P3 | 0.8872 | 0.8872 ± 0.0011 | ablation_vrc2.full_p3 | 保留 |
| N20 | Table4 | Single ESM2-650M | 0.8711 | 0.8711 | ablation_vrc2.single_esm2_650M | 保留 |
| N21 | Fig4J | clean n | 5742 | 5742 | 7226*0.8 - 39 | 保留（不是错误） |
| N22 | Table3 | Internal EpiCENSUS | 0.8615 | 0.8615 | baselines_full.json:Internal-hfc OURS（另有两个不同配置的 0.8250 / 0.8504，勿混用） | 保留 + 注明配置 |
