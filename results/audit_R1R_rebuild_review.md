# AUDIT-R1R 报告：R1 重建版复审（extract_peds_embeds.py + esm_local_roots.py）
> 审计人：strict-auditor · 2026-09-10 · 解释器：PGPR-PHYTOSHIELD env
> 对象：重建版 extract_peds_embeds.py（675 行）+ 新建 esm_local_roots.py
> 方法：全文件逐行审查 + 路径/解析实测 + py_compile + 裸/带参双冒烟复跑。

## 一、AUDIT-R1 处置逐项核验——全部落地（实测证据）

| 项 | 处置 | 核验 |
|---|---|---|
| P0-1 fp16 | :232-233 torch_dtype=float16；:251 .detach().float().cpu().numpy() pool 前 upcast | ✓ |
| P0-2 BOS/EOS | esmc :299-300 / esm3 :340-341 zeros+[:,1:-1]=True；esm2 维持 add_special_tokens=False+attention_mask 精确残基；meanmax_pool :360 全 False 防御 | ✓ |
| P0-3 心跳契约 | :195 os.environ.get("SCHEDULER_LOG_DIR") or rg.LOGS_DIR | ✓ |
| P0-4 concat 产物 | assemble_final :504-561：塔序=TOWER_ORDER（trigger 契约序 :70）、跨塔 id 严格一致校验 :522-525、5248/10496 精确断言 :531-534、emb_ids.txt :545-547、全局 manifest 双 sha256 :554-555、assemble 阶段 touch_progress :538-539；main :664-665 tower=all 触发 | ✓ 冒烟实测 mean=[12,5248]/meanmax=[12,10496] 精确命中 |
| P0-5 链路 | lead 以 JSON v2 解决（按分工不重审）；fasta 默认统一 processed/peds_15mer_unique.fasta（实测存在）文件名二义消除 | ✓ |
| P1-1 esmc 回退 | :279-289 ESMProtein.encode 失败→tokenizer 直调+pad_sequence；无回退可用时明确 raise 不静默 | ✓ |
| P1-2 esm3 诊断 | :305-314 ImportError 诊断指向 ESM3_ROOT（但见下新 P0——该常量本身错） | 部分 ✓ |
| P2 finally 释放 | :490-493 release lock + model=tok=None + gc + empty_cache（顺序正确，empty_cache 不再空转） | ✓ |
| manifest str 键 | :462 key=str(ci) 保留 | ✓ 三塔第二遍实测 new=0 skipped=2 |

## 二、esm_local_roots.py 复审——PASS
- install(strict=True)：缺根 raise、绝无联网回退（:42-60），实测 install OK。
- resolve 实测三塔全中：esm2_3B→C:/PLM/models/esm2_3B ✓；ESMC_600M_202412→HF cache snapshot e4d83bc7（实测探明）✓；ESM3_sm_open_v0→C:/PLM/models/esm3_sm ✓。
- 设计合理：ESMC 动态发现 HF snapshot（:32-39），与 esm SDK registry 命名解耦。

## 三、实测复验
- py_compile 两文件 PASS。
- 裸 `--smoke`：exit 3（sir0 gate 拦截，见 MINOR-1）。
- `--smoke --chain-local`：全 PASS——三塔双遍（第二遍全 skip）、心跳子进程 alive 行实测、ASSEMBLE mean=[12,5248]/meanmax=[12,10496]、emb_ids 断言、exit 0。

## 四、新发现——必须修后方可放行
### [P0] load_esm3 硬编码不存在的根路径：esm3 塔加载必崩
- :61 `ESM3_ROOT = "C:/PLM/models/ESM3_sm_open_v0"` **实测 isdir=False**；真实根是 `C:/PLM/models/esm3_sm`（esm_local_roots 映射，resolve 实测返回正确）。
- :315 `ESM3.from_pretrained(ESM3_ROOT, ...)` 用不存在路径 → esm3 塔加载即崩（gpu_smoke 第一跑会炸在第三塔）。
- 根因：load_esmc 走了 `esm_local_roots.resolve(ESMC_NAME)`（:259），load_esm3 却绕过 resolve 硬编码常量——run_tower :434 的 install(strict=True) 校验的是映射表（esm3_sm 存在→通过），strict 校验被 :315 绕过，形同虚设。
- 修法（一行级）：load_esm3 内 `root = esm_local_roots.resolve(ESM3_NAME)`，:315 与 :309-314 诊断改用 root。

### [MINOR-1] --smoke 不再豁免 sir0 gate
:645 对所有路径先 gate → 裸 `--smoke` exit 3（实测）。旧版 CPU 冒烟豁免 gate。不影响生产链路（gpuq 注入 TASK_ID），但裸跑自检被拦。建议：smoke/gpu-smoke 路径豁免，或团队约定冒烟一律带 --chain-local（chief 本次实测即如此）。

### [NOTE-1] 存盘 dtype fp32 vs 旧管线 fp16
chunk/concat 均以 fp32 落盘（旧版 chunk astype(float16) 后存）。SPEC 未钉 dtype，fp32 更准；但与旧管线"确定性逐位复现"存在 fp16 量化级数值差（预计被 ±0.005/±0.01 锚点容差吸收）。交 lead 裁决：若要求与旧产物逐位对齐，落盘前 astype(np.float16)；否则接受 fp32 并在 manifest 注明。

### [NOTE-2] smoke 不再强制 EPIPREV_CPU=1
dry mock 全 numpy 不碰 GPU，device=cuda 仅为打印，无实质影响。旧版"smoke=CPU 纪律"约定已无必要，记录在案。

## 五、结论
**R1 重建版 = 仍 FAIL，仅剩 1×P0（load_esm3 错路径，一行级修复）。**
修完该行并重跑 `--smoke --chain-local` 后，我即复验放行。其余全部处置（P0×5/P1×2/P2 + manifest 键）实测落地，esm_local_roots.py PASS。

---

## 六、终验记录（AUDIT-R1F，2026-09-10）——**PASS，放行**
P0 修复实测核验：
- load_esm3 :310/:317 诊断与加载分支均走 `esm_local_roots.resolve(ESM3_NAME)`，install(strict) 校验不再被绕过 ✓
- :61 ESM3_ROOT 常量纠正为 "C:/PLM/models/esm3_sm"，实测 isdir=True，与 resolve 返回值一致 ✓
- MINOR-1 采纳：main :654-657 --smoke 分支前置豁免 sir0 gate，--gpu-smoke 维持 gate ✓

终验实测：py_compile PASS；裸 `--smoke`（无 --chain-local、无环境变量）exit=0，三塔双遍续跑 skip 全部生效（new=0 skipped=2 ×3），ASSEMBLE mean=[12,5248]/meanmax=[12,10496] 精确命中，CPU SMOKE ALL PASS。

**最终结论：R1 = PASS，同意 gpuq 放行。** 遗留 [NOTE-1] fp32 vs fp16 存盘 dtype 交 lead 裁决（不阻塞）。
