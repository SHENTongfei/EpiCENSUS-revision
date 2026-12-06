# AUDIT-R3 报告：fuse_plm.py（含 baselines.py stratified_split 联审）
> 审计人：strict-auditor · 2026-09-10 · 解释器：PGPR-PHYTOSHIELD env
> 方法：逐行静态审查 + 独立动态验证（%TEMP%/audit_r3_verify.py，结果 audit_r3_result.json）+ 冒烟证据复核 + py_compile 复跑。
> 未修改任何项目文件。

## 一、动态验证结果摘要（audit_r3_result.json）
| 项 | 结果 |
|---|---|
| V1 二值 split 确定性/类平衡/val_frac=0.2/不相交有序 | 全 true |
| V2 连续 y 10 分位桶（buckets=10，train/val 均值 0.3488/0.3507 vs 总体 0.3492） | true |
| V3 ef10 对齐 bug 复现（run_mode 口径 0.8772 vs 正确对齐 1.0） | **bug_confirmed=true** |
| V4 pinned_prob 仅 ±30 饱和/单调/无 NaN | 全 true |
| V5 row_exists 键缺 task 碰撞 | true |
| py_compile fuse_plm/baselines/plm_cells | PASS |

## 二、fuse_plm.py（R3）结论：**FAIL（1×P0）——修复 P0 后方可进链**

### [P0] ef10 二值真值对齐错误（修复②实现有 bug）
- 位置：fuse_plm.py:430 `m = reg_metrics(y[va], raw, y_bin=y_bin)` 传入**全量** y_bin；:296 `ef10 = ef_topk(y_bin, pred, 0.10)`；:265 `top = np.argsort(-pred)[:k]` 的索引范围是 val 长度，却被用来索引全量 y_bin → 取到全集**前 n_val 行**而非 val 行，ef10 语义完全错误。
- 动态复现：n_val=20 / N=100 时，现行口径 ef10=0.8772，正确对齐（y_bin[va]）=1.0。
- 影响面：**仅 reg 任务 ef10 列**——锚点 zca_concat reg ef10 6.63/6.56（seed 0/1）会被污染。spearman 0.598/0.580 不受此 bug 影响（spearman 用 y[va] 正确对齐）；clf 锚点（B3/logit_stack/Y2 mcc）全不受影响（ef10 只在 reg 路径）。
- 修复建议：:430 改传 `y_bin[va] if y_bin is not None else None`；main()（:493-495）加载 y_bin 后加断言 `len(y_bin)==len(y)`（同序前提）。

### PASS 项（证据=文件:行号）
1. clip-before-exp 评估公式：:39-42 与 SPEC 逐字一致；仅评估路径使用（:271、:441），训练 :87/:96 raw logits + BCEWithLogitsLoss 无 clip 泄入；动态复证 V4 全绿。
2. 可学习温度：:79/:138/:202 均 `self.log_temp.exp()` 参数方法，无模块 t.exp() 引用。
3. esm3 通道 L2 归一化：所有入口覆盖——single :365-366、concat/zca :371-373、sag/full :383-384、logit_stack :405-406/:415-416；l2norm_rows :47 防除零。
4. head 结构：FusionNet :74-75 Linear(d,128)→ReLU→Linear(128,1)，无直出头；SagNet/GatedNet 同规。
5. logit_stack：:400-423 三单塔 logits + LogisticRegression stacker；同 seed 重建第二遍模型自洽（确定性）；5 seeds 由外层 seed 循环承担。
6. dump-preds 契约：:443-447 preds/y/ids/tag 四键落盘（冒烟 npz_keys 复核一致），atomic_write。
7. ZCA 无泄漏：:374-378 仅 train 拟合、train/val 分别 transform。

### WARN 项
1. **row_exists 幂等键缺 task 且 main 未接线**：:323-332 键=(mode,plms,seed)，同键 clf/reg 碰撞（V5 实锤）；且 main :496-500 直接 append_row，未调用 row_exists——幂等防线当前无效。接线前必须：键加 task 列 + main 接入。
2. **VALID_MODES(:35) 死变量且与实际支持不符**：缺 single:*/full_minus_*（run_mode :362/:382/:393 均支持）；若 trigger 引用会误拒。建议修正或删除。
3. **fuse 侧 dump 缺 purge_before_write**：:446 只 atomic_write_bytes；SPEC §3 要求 write_guard 式 purge-before-write（baselines.py:229 有）。轻度纪律违规。
4. 多 npz 输入时 ids 静默取第一个（:481 setdefault），无跨塔 ids 一致性断言——防呆缺失。

## 三、baselines.py（R2 联审部分）结论：**PASS（附 1 项未决风险）**
1. stratified_split（:37-61）：二值路径动态验证全绿（确定性/类平衡/val_frac/不相交有序）——**peds_rf 0.6873±0.0185 / peds_mlp 0.6280±0.0029 / Dolphyn RF 0.6760/0.7686/0.9914 走二值路径，不受修复①影响**。连续 y 10 分位桶功能正确（V2：恰 10 桶、双臂均值对齐总体）。
2. 修复①与旧管线逐位一致性：**无法静态确认**——D:/EpiPrev/code 已随盘灭失（实测路径不存在），无旧 split 源码可对照；C:/EpiPrev 台账亦无记录。zca_concat reg 0.598/0.580（seed 0/1）必须**动态对拍裁决**：跑 seed 0/1，若 spearman 漂出 ±0.01，需 lead 从记忆台账找回旧 split 定义重新裁决。这是 R3 唯一未决锚点风险。
3. head :113-114 合规；BCEWithLogitsLoss :115/:133-134；SmoothL1 reg 路径 ✓。
4. 裸 expit（:154）为 B3 锚点 parity 有意设计（docstring :7-9 声明，SPEC clip 规格仅适用 fuse_plm 评估）——合规，但复现报告须明示两模块评估口径差异。
5. dump-preds + purge_before_write（:229-232）合规。
6. plm_cells.py：split-lock 4/4 强制门（:54-77）+ stratified_split 同源 import（plm_cells.py:27）合规。

## 四、冒烟证据审查（Temp/smoke_fuse2.json）
- clip 4 断言：独立复证通过（V4）。
- 9 clf 模式 finite、npz 契约 keys、deterministic：认可。
- **reg 块 spearman/rmae/ef10/c_index 全 NaN——reg 路径零有效冒烟覆盖**，却被并入"9 模式 PASS"。修复②（y_bin）路径在冒烟中完全未触发。要求 gpu-filler：P0 修复后补 reg 冒烟（合成连续 y + y_bin 对齐用例，断言 ef10 与手算一致）。

## 五、给 chief-commander 的行动项
1. [P0] gpu-filler 修 fuse_plm.py:430（y_bin[va]）+ main 加长度断言；重跑 py_compile + clf/reg 双冒烟。
2. [WARN] row_exists 键加 task + main 接线；VALID_MODES 修正；fuse dump 补 purge。
3. [对拍] zca_concat reg seed0/1 动态对拍 0.598/0.580（修复①逐位一致性的唯一裁决途径）。
