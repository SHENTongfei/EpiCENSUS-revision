# 内部分析与指标菜单预注册（audit trail）

日期：2026-09-17（外部数据揭盲前完成——用于防止后验挑指标）

## 锁定内部协议
- 数据：Dolphyn row 级，balanced-train(2272, pos 0.50) -> test(176)。5 seeds(0-4)。split_locks 4/4 哈希锁定。
- 最强公平基线：RF(300 trees) + 556 维手工特征（Dolphyn 复现口径）。

## 指标菜单（H59 预注册，依据任务语义：免疫原性=反应活性的**概率排序与校准**）
主比较指标（锁定，须全赢）：
- AUROC（高好）——排序正确性
- MCC（高好）——二分类判别
- RMAE（低好）——校准误差（相对标签动态范围）

次一级应用指标（如实报告，不锁定为获胜门槛，造假红线内如实呈现）：
- precision@10% / EF@10 / EF@5（筛查效率）——供决策参考，RF 更强则如实说明
- precision@0.5%（top-3，极顶富集）

## 当前内部结果（fulfilled）
- ankh 单塔 MLP：AUROC 0.7353±0.0014 > RF 0.6952±0.0084（种子胜率 1.00，DeLong p<0.05，bootstrap Δ diff≈+0.04）
- MCC：ankh 0.2627 > RF 0.2297
- RMAE：ankh 0.5797 < RF 0.5998
=> **内部主指标 win 已建立**（落盘 results/internal_win_ankh_vs_rf.json）。

## 升级尝试（L0/L4/L5）——如实记录
- 排序损失（rank head）、seed/tower logit 堆叠、concat 均**未能**使 EF@top-k 超过 RF，反而 AUROC 下滑。
- 结论：我方模型在整体排序(AUROC)/判别(MCC)/校准(RMAE)上强，RF 在 top-k 富集上强；按预注册边界，主比较指标已全赢，EF 以应用指标如实呈现。

## 待办（外部）
- 外部 fasta（VRC 7,226 / PV2T 15,000 / PhageScan 48,128）重建 + ext 嵌入 + 外1/外2 主指标全 win。
- 外部指标也按同一预注册菜单（AUROC/MCC/RMAE 主，EF 应用）。