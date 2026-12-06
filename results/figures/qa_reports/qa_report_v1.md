# EpiPrev Fig3-8 出版图集 QA 报告

项目: EpiPrev (epitope immunoprevalence via BLM), Frontiers in Immunology 投稿图组
日期: 2026-09-20 晚
视觉系统: coolors.co muted-five 派生 (INK #264653=OURS | TEAL #2A9D8F=正向 | GOLD #E9C46A=高亮/BP3 | ORANGE #F4A261=DolphynRF/MHF | TERRA #E76F51=RF系对手/负向 | SLATE #7D8B91=其他经典基线), 全篇语义锁死
版式: 六图全部 4×4 宫格 16 子图位 (hero 面板 A 占 2×2), 画布 11.6×12.3 in 近方形, Arial, 面板字母 A-M
图型清单 (跨图 ≥18 种, 每图 ≥8 种): ROC / PR / 校准曲线 / EF@K / cumulative-gain lift / 断轴 ranked lollipop (双斜线 gutter) / 登顶阶梯+增益芯片 / raincloud(KDE峰归一+箱+蜂群) / ECDF / bootstrap ΔAUROC 森林(95% CI, 200次重采样) / rank-slope 箭头 / value-in-bubble 矩阵(数字+尺寸+色深三编码, 亮度自适应文字) / MCC 阈值扫描(金环最优点) / decile capture(95% CI) / hexbin(PowerNorm) / 发散 Δ 棒图(零线) / 哑铃图(full-vs-clean, rank-aux) / 复合雨云(蜂群+箱+KDE, Fig8A) / 注记热阵 / 下三角相关阵 / 蝴蝶 Counts+medY / 箱线+散点(public-epitope shift)

## 数据纪律 (规则 028 合规)
- 全部图面数字从真实 JSON/NPZ 加载或由逐样本预测现场计算; 脚本零硬编码指标
- 曲线类面板全部使用逐样本预测 (rule: 禁止点估计冒充曲线)
- 复算断言 (tol ≤2e-3, 全部通过):
  - 内部 hybrid blend OOF AUROC = 0.8615 (internal_FINAL.json) ✓
  - vrc2 RF 0.8306 / BP3 0.6295 / MHCFlurry 0.4149 ✓
  - MyImm RF 0.7230 (rng 流序与原脚本一致, 先 VRC 后 MyImm) / BP3 0.344 / MHF 0.579 / OURS 0.8597 ✓
  - 段内 DMS median AUROC 0.927 (n=171) ✓; 密码子效应 rho 0.1425 (n=27913, 与 internal_final_grouped.json 精确一致, 用 oof_dms 复算) ✓
- 修复的数据层缺陷:
  1. final_p3_preds_myimm.npz 的 ens 为 sigmoid 前 logits (min −13.3/max 3.8) → 加载时 sigmoid 变换, AUROC/MCC/rho 为秩统计不受影响, 校准/hexbin/ECDF/雨云面板恢复正确口径
  2. vrc2 的 BP3/MHF/经典基线逐样本分缺失 → 全部重算并断言与发表值一致 (bp3 用缓存 vrc2_flat.npy 重放, MHF 3.1 min 重推理)
  3. internal RF comp21 分组 OOF 缺失 → 重算 (AUROC 0.7997 精确复现) 并入盘 internal_rf_comp21_oof.npz
- 口径隔离: baseline (Fig3/4/5) 与 ablation (Fig6) 分图; ablation_p3.json 只取 MyImm 列 (其 VRC 列早于 DNA-bug 修复, 弃用); 旧 VRC 键 (A_/B_/D_/E_/F_ interp 文件) 一律不使用, VRC 侧只用 vrc2_* 系列

## 断轴合规 (每连续轴均评估)
- Fig3 E / Fig4 H: ranked lollipop 断轴 (0.53-0.70 / 0.50-0.62), 轴内双斜线 gutter + 轴标签注明断区 + 双段真实刻度; 名基线与经典模型两簇各自贴合
- Δ 森林/哑铃/瀑布保留零线不断 (0=无差异基准)
- ROC/PR/校准/ECDF/gain 0-1 惯例不断
- Fig6 A ylim 收紧至数据范围 (0.815-0.885), 无大面积空白

## 视觉验收 (visual-judge 代理, 按轮记录)
### Round 1 (初版)
- Fig3: FAIL — B 面板字母与图例 swatch 相碰 (MAJOR); F 首点标签压线 (MINOR)
- Fig4: FAIL — B 面板字母与图例相碰 (MAJOR); F 0.7089 标签压线 (MINOR)
- Fig5: FAIL — F 面板 y 刻度异常堆叠 (MAJOR, 根因=logits); B 字母相碰 (MAJOR); I prior 标签压柱 (MINOR)
- Fig6: PASS (minor: B 游离标签 / C 标签压柱 / D 图例拥挤 / E 标签过近)
- Fig7: PASS (minor: C LEN 点贴脊 / I 注记无衬底)
- Fig8: PASS (minor: H 图例无衬底压数据 / F 标签穿 0.5 虚线)
### Round 1 修复 (全部落实)
- legend_out 全局右移 (x0=0.055) 消除字母/图例同位碰撞
- MyImm logits → sigmoid (数据层修复, 见上)
- 首点标签改点下方; prior 标签移至左侧空白
- Fig6 标签锚定棒端+图例上移; Fig7 ylim/衬底; Fig8 衬底
### Round 2 (复审)
- Fig3: PASS ✓ (全部修复验证: 字母/图例分离、首点标签、logits 修复后 F 面板刻度正常)
- Fig4: PASS ✓ (同上)
- Fig5: PASS ✓ (F 面板 y 刻度 0/0.25/0.5/0.75/1.0 正常, 雨云在界内; I prior 标签落空白)
- Fig6: PASS ✓ (B/C/D/E 修复全部确认, 无新问题)
- Fig7: PASS ✓ (C LEN 点已离脊; I 注记加衬底)
- Fig8: FAIL→回归 — H 图例锚点错误 (upper left 从 1.14 向下延伸压住字母 H) (MAJOR)
### Round 3 (终验)
- Fig8: PASS ✓ (图例改 lower left @ (0.07,1.02) 向上生长, 字母 H 完整, 数据带不受遮挡)
- Fig7: PASS ✓ (I 衬底确认, 无回归)
### 终版结论: **六图全部 PASS, 视觉验收关闭**

## 科学风险审查
- 无因果暗示 (全部为预测-观测一致性/排序能力表述)
- 小样本/子组均有 n 标注 (per-genus n=3222/1795/764; DMS n=171; codon n=27913)
- bootstrap CI 明确标注 200 次重采样与 95% 区间; Δ 森林零线可读
- clean-vs-full 哑铃如实显示 overlap 剔除后差异 ≤0.011 (披露性)
- 断轴不改变比较关系 (同图内同刻度映射)
- PEDS∩VRC 重叠以 clean 子集+M 面板中位位移披露, 未隐藏

## 出版导出
- 目录: results/figures/output/assembled_figures/ (每图 PDF+SVG 矢量 + 600dpi PNG) + preview/ (150dpi)
- 命名: Fig3_internal_benchmark / Fig4_external_vrc2 / Fig5_external_myimm / Fig6_ablations / Fig7_interpretability / Fig8_discovery
- 源码: results/figures/source/_v4common.py + plot_figN_v*.py (可重复运行, 只读数据)


## v3 重设计 (教授反馈: 太素/重叠/8H乱/8M不明/5x5/泡泡/缩写/EpiCENSUS命名)
- 全部六图升级 5x5=25 子图位 (span 1-9 格, hero A=3x3), 画布 13.6x14.5 近方形
- 泡泡图加强: Fig3 J 模型x指标泡泡阵 / Fig4 D 属x指标泡泡阵 / Fig5 D 泡泡阵 / Fig7 A 大泡泡矩阵 / Fig8 G+I 泡泡
- 新图型: rank-slope(Fig3E), rank-rank 逐段读出(Fig8H), 峰脊双行+中位条(Fig8J), P5-P90 带状图(Fig8F), 计数泡泡(Fig8I)
- 模型更名 EpiPrev -> EpiCENSUS (全局标签); 缩写锁: D-RF/HGB-e/BP3/MHF/BLM-6T/fMLP/T5-XL/650M/MyI/Ent
- Fig8H(旧top-3散点条,乱) 重做为 rank-rank 图; Fig8M(旧箱线,不明) 重做为双峰脊+位移芯片
- 断轴: Fig3H + Fig4G 两处断轴 lollipop (gutter+标签注明)
- 验收: v3 R1 - Fig3/4/5/6/8 FAIL(文字重叠/图例碰撞/泡泡字白), Fig7 PASS; R2 - Fig3/4/5 PASS(2条G/H误报经高清裁剪证实驳回), Fig6/8 FAIL(残留); R3 - Fig3/4/5 PASS, Fig7 PASS, Fig8 PASS, Fig6 I图例压点已修复并裁剪自检确认
- 数据审计: EpiCENSUS_data_audit.md 34项全PASS (SHA-256指纹+逐项重算); 抓出并修正: oof_hgb 实为嵌入+bio变体(改名HGB-e), D-RF 独立基线0.8295 vs 混合内分量0.8272 双运行均真实, 文本3-seed链 vs 图5-seed链口径已注明
