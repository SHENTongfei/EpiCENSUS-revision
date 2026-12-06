# EpiCENSUS / EpiPrev —— 接手材料总索引（绝对路径版）

> **生成时间**：2026-09-15 21:30（实际扫描 `C:\EpiPrev` 全树，非引用旧台账）
> **项目根目录**：`C:\EpiPrev\`
> **磁盘**：C 盘（NVMe，健康）｜总 940.6 GiB，已用 788.5 GiB，**剩余 152.0 GiB**
> **数据完好性**：`logs/data_inventory.json` 复跑结果 = **36 个文件全部在盘，0 缺失**（518.55 MiB）
> **铁律**：不看 D 盘（坏道外接盘）；不删数据/记忆；不下载新东西

---

## ★ 接手就只看这三个文件（其余都是它们的支撑证据）

| 顺位 | 绝对路径 | 大小 | 作用 | 读多久 |
|---|---|---|---|---|
| **1** | **`C:\EpiPrev\HANDOFF.md`** | 107,027 B | **人读总纲**。22 章：速览→目标铁律→成绩→方法→文件地图→卡点诊断→操作指导→团队→记忆→网络→**数据溯源**→**复现配方**→命令手册→故障表→数据字典→对拍标准→环境隔离→时间线→检查清单→**必引文献**→**清理边界**→变更记录 | 40–60 min 通读 |
| **2** | **`C:\EpiPrev\REPRO_PARAMS.json`** | 94,150 B | **机器读全参数**（schema `epiprev.repro_params/v3`，23 大节）。所有数值带 `evidence_tag` | 检索式使用 |
| **3** | **`C:\EpiPrev\REBUILD_SPEC.md`** | 8,574 B | **技术契约**（唯一规格书）。解释器、路径、开关、零下载铁律 | 10 min |

> 这三份读完 = 100% 接手。**其余所有文件都是这三份文档引用的"证据原件"**，需要核实时再翻。

---

## 一、核心文档（3 件）

| 绝对路径 | 字节 | 说明 |
|---|---|---|
| `C:\EpiPrev\HANDOFF.md` | 107,027 | 接手总纲（v3.3，22 章） |
| `C:\EpiPrev\REPRO_PARAMS.json` | 94,150 | JSON 级全参数（v3，23 节） |
| `C:\EpiPrev\REBUILD_SPEC.md` | 8,574 | 技术契约 |

### 索引工具（本轮新增）
| 绝对路径 | 字节 | 说明 |
|---|---|---|
| `C:\EpiPrev\MATERIALS_INDEX.md` | 本文件 | **材料总索引 + 接手阅读路线** |
| `C:\EpiPrev\code\make_data_inventory.py` | 12,795 | **数据实物盘点脚本（只读，可随时复跑自检）** |
| `C:\EpiPrev\logs\data_inventory.txt` | 14,232 | 盘点结果（人读，36 文件逐条） |
| `C:\EpiPrev\logs\data_inventory.json` | 18,374 | 盘点结果（机器读） |

### 环境与重建（2026-09-15 新增）
| 绝对路径 | 字节 | 说明 |
|---|---|---|
| **`C:\EpiPrev\ENV_RECIPE.md`** | 新增 | **运行环境重建配方**：三步重建 + 四道验收闸 + 六个关键点 + **全机 14 个环境体检表** |
| `C:\EpiPrev\results\env_backup\plm_master_pip_freeze.txt` | 12,480 | **287 包精确定版本（唯一权威配方，pip-only venv 无 conda-meta）** |
| `C:\EpiPrev\results\env_backup\plm_master_pip_list.json` | 12,841 | 同上，结构化 |
| `C:\EpiPrev\results\env_backup\plm_master_runtime_fingerprint.json` | 625 | torch/CUDA/esm/sklearn 指纹 |
| `C:\EpiPrev\results\env_backup\sitecustomize.py` | 1,628 | ★ **本地 ESM 路由补丁（漏了 ESM3 必炸）** |
| `C:\EpiPrev\results\env_backup\ENV_BACKUP_REPORT.json` | — | 备份总报告 |
| `C:\EpiPrev\logs\env_sizes.txt` / `env_sizes.json` | 新增 | 全机 14 环境体积实测 |
| `C:\EpiPrev\code\backup_env_recipe.py` | 新增 | 环境配方备份脚本 |
| `C:\EpiPrev\code\env_sizes_all.py` | 新增 | 全机环境体积测量脚本 |
| `C:\EpiPrev\code\env_size_probe.py` | 新增 | 单环境体积测量（增量落盘） |
| `C:\EpiPrev\code\env_inventory.py` | 新增 | 环境清点脚本 |

---

## 二、数据（`C:\EpiPrev\data\`，250 文件 / 628,361,498 B）

### 2.1 训练集（内部主集 PEDS）
| 绝对路径 | 字节 | 内容 |
|---|---|---|
| `C:\EpiPrev\data\raw\Dolphyn-src\Dolphyn-main\dolphyn\trainingdata\peds_features_15mer.csv` | 3,988,376 | 手工特征表 556 维 |
| `C:\EpiPrev\data\raw\Dolphyn-src\Dolphyn-main\dolphyn\trainingdata\peds_labels_15mer.csv` | 171,205 | 标签表 y1 |
| `C:\EpiPrev\data\raw\hfc_pubEpitopes.csv` | 87,109,608 | 序列大表（46,071 行） |
| `C:\EpiPrev\data\processed\peds_15mer_unique.fasta` | 184,272 | fasta（3,433 unique） |
| `C:\EpiPrev\data\processed\peds_15mer_all.fasta` | 208,761 | fasta（3,456 all） |
| `C:\EpiPrev\data\processed\row2peptide.tsv` | 201,865 | 行→肽段映射 |
| `C:\EpiPrev\data\processed\fasta_stats.json` | 1,082 | fasta 统计 |
| `C:\EpiPrev\results\split_locks.json` | 296,398 | **划分锁**（四哈希 + counts + 接线锚点） |

> 另有 `trainingdata\` 下 20/25/30/35/40/45mer 多长度版本，本项目**只用 15mer**。

### 2.2 外部集 E1 / E3（GitHub repo 内）
| 绝对路径 | 字节 | 集 |
|---|---|---|
| `…\Dolphyn-main\data\VRC_reactivity_validation.csv` | 536,783 | **E1 VRC**（7,226 肽） |
| `…\Dolphyn-main\data\PhageScan_peptide_logHFC.csv` | 8,477,045 | **E3 PhageScan**（48,128 tiles） |
| `…\Dolphyn-main\data\PhageScan_sampleAnnotation.csv` | 1,885 | E3 样本注解 |
| `…\Dolphyn-main\data\PhageScan_PeptideAnno.tsv` | 32,860,303 | E3 肽注解 |
| `…\Dolphyn-main\data\PhageScan_pilot_proteinClusterReps.faa` | 949,410 | E3 蛋白簇 |

> 完整前缀：`C:\EpiPrev\data\raw\Dolphyn-src\Dolphyn-main\`

### 2.3 外部集 E2 / E4 / E5 / E6（OSF 6ht43）
> ⚠️ **目录 `C:\EpiPrev\data\raw\osf_6ht43\` 下文件以 OSF 短 ID 命名、没有扩展名**，语义名要对映射表。

| 短 ID（即文件名） | 语义名 | 字节 |
|---|---|---|
| `63e0281078a62305dd99dae1` | PV2Tannotation.csv | 1,669,854 |
| `63e028041e968605d5b25792` | PV2T_meta.tsv | 8,015,139 |
| `63e028282781fc067c00a319` | PV2T_meta_with_IDs.csv | 8,886,646 |
| `63e028ee1e968605d5b258a8` | PV2species.csv | 2,209 |
| `63e0291a2781fc06850094f7` | counts_annotated_MyImmunity.csv | 60,197,316 |
| `63e029386946a006067a3f59` | scores_MyImmunity.csv | 107,396,589 |
| `63e0297278a62305dc99d911` | counts_annotated_TBprog.csv | 19,973,841 |
| `63e0298578a62305dd99dd78` | Zscores_TBprog.tsv | 50,697,110 |
| `63e028fe6946a005f97a44e0` | Zscores_SISCAPA.tsv | 10,065,945 |
| `63e029077d01870674bc48b8` | counts_annotated_SISCAPA.csv | 5,257,489 |

> 全量映射表：**`C:\EpiPrev\logs\osf_names.txt`**（102 行）｜关键 7 个：`C:\EpiPrev\logs\osf_key_files.txt`
> 目录总计 **103 文件 / 404,539,501 B**，与 OSF API 声明总数完全一致 ✅

### 2.4 论文与补充材料
| 绝对路径 | 字节 | 说明 |
|---|---|---|
| `C:\EpiPrev\data\raw\dolphyn_suppl\41467_2024_45601_MOESM1_ESM.pdf` | 2,828,722 | MOESM1 |
| `…\MOESM2_ESM.pdf` | 429,806 | MOESM2 |
| `…\MOESM3_ESM.pdf` | 257,986 | MOESM3 |
| `…\MOESM4_ESM.zip` | 1,077,817 | MOESM4 = SourceData |
| `C:\EpiPrev\data\raw\nature_s41467-024-45601-8.html` | 425,510 | 论文页存档 |
| `C:\EpiPrev\data\raw\zenodo_10448728.json` | 4,696 | Zenodo record 元数据 |
| `C:\EpiPrev\data\raw\Dolphyn-main.zip` | 17,188,887 | GitHub 源码包原件 |

### 2.5 空目录（**不是丢数据，是还没生成**）
| 绝对路径 | 状态 |
|---|---|
| `C:\EpiPrev\data\external\` | 空 → 三个外部集 fasta **尚未构建** |
| `C:\EpiPrev\data\splits\` | 空 → 划分产物未落盘（锁在 `results\split_locks.json`） |
| `C:\EpiPrev\data\peds_15mer\embeddings\` | 空 → **内部嵌入一步都没跑**（卡在 esm2 加载） |

---

## 三、代码（`C:\EpiPrev\code\`，25 个脚本 + 22 个 pycache）

| 绝对路径 | 字节 | 作用 | 优先级 |
|---|---|---|---|
| `C:\EpiPrev\code\extract_peds_embeds.py` | 32,363 | **核心：内部三塔嵌入提取**（含 tier0b 加载器 + 分片键映射） | ★★★ |
| `C:\EpiPrev\code\extract_external_embeds.py` | 30,992 | 外部集三塔嵌入提取 | ★★★ |
| `C:\EpiPrev\code\fuse_plm.py` | 19,006 | **多 PLM 融合梯子（9 模式）** | ★★★ |
| `C:\EpiPrev\code\trigger_post_embeds.py` | 14,141 | 嵌入后接力（B0/B2/B3 → 融合 → Y2） | ★★★ |
| `C:\EpiPrev\code\baselines.py` | 9,872 | RF / MLP 基线 | ★★★ |
| `C:\EpiPrev\code\plm_cells.py` | 9,905 | PLM 单元定义 | ★★ |
| `C:\EpiPrev\code\chain_driver.py` | 8,153 | 链式驱动（`PY_EXE` 已切 EpiPrev） | ★★ |
| `C:\EpiPrev\code\rebuild_split.py` | 7,703 | **划分重建**（生成 split_locks 四哈希） | ★★ |
| `C:\EpiPrev\code\y2_calibration.py` | 5,898 | Y2 校准 | ★★ |
| `C:\EpiPrev\code\build_peds_fasta.py` | 5,112 | fasta 构建 | ★★ |
| `C:\EpiPrev\code\_runtime_guard.py` | 4,751 | 运行时守卫（DSR 开关） | ★★ |
| `C:\EpiPrev\code\launch_when_gpu_free.py` | 4,155 | 等 GPU 空闲再点火 | ★ |
| `C:\EpiPrev\code\esm_local_roots.py` | 2,741 | ESM 本地权重路由 | ★★ |
| `C:\EpiPrev\code\make_data_inventory.py` | 12,795 | **数据实物盘点/自检** | ★★ |
| `C:\EpiPrev\code\osf_dl.py` | 4,168 | OSF 全量下载器 | ★ 证据 |
| `C:\EpiPrev\code\osf_walk.py` | 2,101 | OSF 目录遍历 | ★ 证据 |
| `C:\EpiPrev\code\osf_probe.py` | 1,236 | OSF 探测 | ★ 证据 |
| `C:\EpiPrev\code\zenodo_retry.py` | 4,268 | Zenodo 下载重试 | ★ 证据 |
| `C:\EpiPrev\code\dl_stage1.py` | 6,170 | 一阶段下载 | ★ 证据 |
| `C:\EpiPrev\code\dl_moesm.py` | 2,168 | Springer 补充材料下载 | ★ 证据 |
| `C:\EpiPrev\code\nature_page.py` | 1,827 | 抓 Dolphyn Data availability | ★ 证据 |
| `C:\EpiPrev\code\nature_2023_page.py` | 1,764 | 抓 Kelley2023 Data availability | ★ 证据 |
| `C:\EpiPrev\code\net_probe.py` | 2,785 | 网络/代理探测 | ★ 证据 |
| `C:\EpiPrev\code\patch_repro_params_v3.py` | 10,665 | JSON v3 补丁（一次性） | ☆ 可删 |
| `C:\EpiPrev\code\patch_repro_params_v3b.py` | 3,543 | JSON v3b 补丁（一次性） | ☆ 可删 |

---

## 四、结果与审计（`C:\EpiPrev\results\`，56 文件 / 387,159 B）

| 绝对路径 | 字节 | 说明 | 优先级 |
|---|---|---|---|
| `C:\EpiPrev\results\split_locks.json` | 296,398 | **划分锁：1:1 复现铁证**（四 sha256 + counts + 接线锚点原值） | ★★★ |
| `C:\EpiPrev\results\external_eval_protocol_draft.md` | 8,602 | **外部验证协议**（D2 硬规则 + per-set 指标） | ★★★ |
| `C:\EpiPrev\results\external_validation_inventory.md` | 5,971 | 外部集清单 | ★★★ |
| `C:\EpiPrev\results\frozen_clf_pipeline.json` | 1,735 | 冻结的分类流水线 | ★★★ |
| `C:\EpiPrev\results\y2_label_source_check.md` | 5,438 | **y2 标签源排雷报告**（含三选项） | ★★ |
| `C:\EpiPrev\results\audit_spec.md` | 7,188 | 规格审计 | ★★ |
| `C:\EpiPrev\results\audit_R1_extract_peds_embeds.md` | 7,035 | R1 审计（内部提取） | ★★ |
| `C:\EpiPrev\results\audit_R1R_rebuild_review.md` | 5,437 | R1R 复审 | ★★ |
| `C:\EpiPrev\results\audit_R3_fuse_plm.md` | 5,756 | R3 审计（融合） | ★★ |
| `C:\EpiPrev\results\audit_ext_external_embeds.md` | 5,431 | EXT 审计（**FAIL，待修**） | ★★ |
| `C:\EpiPrev\results\monitor_baseline.md` | 5,549 | 监控基线 | ★ |
| `C:\EpiPrev\results\monitor_sentinel.py` | 5,141 | 哨兵脚本 | ★ |
| `C:\EpiPrev\results\sentinel_state.json` | 693 | 哨兵状态 | ★ |
| `C:\EpiPrev\results\sentinel_log.txt` | 1,280 | 哨兵日志 | ★ |
| `C:\EpiPrev\results\probe_*.txt` / `probe_net_0910.txt` | 284–711 | 网络探测记录 4 份 | ★ |
| `C:\EpiPrev\results\logs\` | 38 文件 | 结果侧日志 | ★ |
| `C:\EpiPrev\results\preds\` | 空 | 预测输出（待填） | — |

---

## 五、日志与证据（`C:\EpiPrev\logs\`，81 文件 / 121,939 B）

### 5.1 数据溯源证据（核数据时必看）
| 绝对路径 | 字节 | 说明 |
|---|---|---|
| `C:\EpiPrev\logs\osf_names.txt` | 5,499 | **OSF 短 ID → 语义名全映射（102 行）** |
| `C:\EpiPrev\logs\osf_manifest.json` | 17,792 | OSF 103 文件元数据 |
| `C:\EpiPrev\logs\osf_summary.json` | 17,324 | OSF 下载结果 |
| `C:\EpiPrev\logs\osf_key_files.txt` | 578 | 关键 7 文件字节校验 |
| `C:\EpiPrev\logs\deliverables_check.txt` | 1,639 | 数据完整性总核对 |
| `C:\EpiPrev\logs\nature_page.txt` | 2,105 | Dolphyn Data availability 原文 |
| `C:\EpiPrev\logs\nature_2023_page.txt` | 1,419 | Kelley2023 Data availability 原文 |
| `C:\EpiPrev\logs\zenodo_7979xxx.txt` | 318 | PEDS 官方归档 7979556 探测失败记录 |
| `C:\EpiPrev\logs\dl_stage1.txt` | 2,552 | 一阶段下载日志 |
| `C:\EpiPrev\logs\data_inventory.txt` / `.json` | 14,232 / 18,374 | **实物盘点结果** |

### 5.2 卡点诊断证据（esm2 加载 SIGSEGV 十次点火）
| 绝对路径 | 字节 | 说明 |
|---|---|---|
| `C:\EpiPrev\logs\ignition_stdout.txt` | 299 | 点火 stdout |
| `C:\EpiPrev\logs\ignition_state.txt` | 212 | 点火状态 |
| `C:\EpiPrev\logs\ignition_process.txt` | 20 | 点火进程 |
| `C:\EpiPrev\logs\r1_smoke_rebuild3.txt` | 1,204 | 最后一次冒烟（SIGSEGV 现场） |
| `C:\EpiPrev\logs\r1_smoke_p0fix.txt` | 1,215 | P0 修复后冒烟 |
| `C:\EpiPrev\logs\r1_smoke_dtype.txt` | 1,215 | dtype 冒烟 |
| `C:\EpiPrev\logs\r1_*verify*.txt`（7 份） | 40–215 | 各轮修复验证 |

### 5.3 环境/资源证据
| 绝对路径 | 字节 |
|---|---|
| `C:\EpiPrev\logs\gpu_occupants.txt` / `2` / `3` | 362 / 4,809 / 3,565 |
| `C:\EpiPrev\logs\gpuq_release_recon.txt` | 2,426 |
| `C:\EpiPrev\logs\gpu_probe_torch.txt` | 87 |
| `C:\EpiPrev\logs\vram_watchloop_5min.txt` | 386 |
| `C:\EpiPrev\logs\zip_inventory.txt` / `2` | 2,488 / 782 |
| `C:\EpiPrev\logs\plm_locate.txt` | 642 |
| `C:\EpiPrev\logs\net_probe.txt` | 1,757 |
| `C:\EpiPrev\logs\pyprocs.txt` | 899 |
| `C:\EpiPrev\logs\sched_usage.txt` | 192 |

---

## 六、调度与任务

| 绝对路径 | 字节 | 说明 |
|---|---|---|
| `C:\EpiPrev\gpuq\tasks_all_rebuild.json` | — | **全量任务定义**（5 处解释器已切 EpiPrev） |
| `C:\EpiPrev\gpuq\tasks_scheduler_ready.json` | — | 调度就绪任务（2 处） |
| `C:\EpiPrev\gpuq\scheduler_config.json` | — | 调度器配置（**注意 `PHYTOSHIELD_` 拼写**） |
| `C:\EpiPrev\gpuq\chain.lock.stale_1788980893479898700` | — | **stale 锁（可删）** |
| `C:\EpiPrev\gpuq\chain.lock.stale_1788984128049754600_deadpid52508` | — | **stale 锁（可删）** |
| `C:\EpiPrev\.task\0910_rebuild\` | 空 | 任务目录 |
| `C:\EpiPrev\handoff\` | 空 | 空目录 |
| `C:\EpiPrev\outputs\` | 空 | 空目录 |

---

## 七、记忆（**永不删除**）

| 绝对路径 | 字节 | 说明 |
|---|---|---|
| `C:\Users\TS\WorkBuddy\2026-09-08-01-41-53\.workbuddy\memory\2026-09-08.md` | 32,398 | 最早，含环境/路线决策 |
| `C:\Users\TS\WorkBuddy\2026-09-08-01-41-53\.workbuddy\memory\2026-09-09.md` | 1,309 | |
| `C:\Users\TS\WorkBuddy\2026-09-08-01-41-53\.workbuddy\memory\2026-09-10.md` | 15,328 | 基座迁移 + ignite8/9 + HANDOFF v3 |
| `C:\Users\TS\WorkBuddy\2026-09-08-01-41-53\.workbuddy\memory\2026-09-11.md` | 3,295 | 实物盘点 + v3.3 |
| `C:\Users\TS\.workbuddy\MEMORY.md` | — | **用户级记忆（跨项目，含 PLM 库实测快照）** |

---

## 八、外部资产（**不在 EpiPrev 下，但项目跑不掉**）

| 绝对路径 | 规模 | 用途 |
|---|---|---|
| `C:\PLM\models\esm2_3B\` | 8 文件 / 15.87 GiB | **塔 1（2560-d）** |
| `C:\PLM\models\esm3_sm\` | 12 文件 / 5.11 GiB | **塔 3（1536-d）** |
| `C:\Users\TS\.cache\huggingface\hub\models--EvolutionaryScale--esmc-600m-2024-12\` | — | **塔 2（1152-d）** |
| `C:\PLM\models\`（合计） | 60 文件 / **41.37 GiB** | PLM 权重总库（2026-09-15 实测） |
| `C:\Users\TS\.cache\huggingface\hub\` | 213 文件 / 7.57 GiB | HF 缓存 |
| 解释器 | `C:\Users\TS\.conda\envs\EpiPrev\python.exe` | py3.11.15 / torch 2.11.0+cu128（**2026-09-16 自 plm_master 复刻**，四道闸验收通过） |

> ⚠️ 2026-09-15 复测：`C:\PLM\models` 由 74 文件变为 60 文件（`esmc_6B` 空壳目录已移除、`protgpt2` 补全为 2.92 GiB、`esm2_650M_2` 已合并）。**三塔权重均在，不影响本项目。**

---

## 九、接手阅读路线（按时间盒）

### ⏱ 5 分钟 —— 只想知道"这项目是什么、卡在哪"
1. `C:\EpiPrev\HANDOFF.md` → **第 0 章 速览**（一张表说清现状 + 立即下一步）

### ⏱ 30 分钟 —— 准备动手
2. `HANDOFF.md` → 第 1 章（目标/铁律）、第 2 章（13 项成绩）
3. `HANDOFF.md` → **第 5 章（唯一卡点：esm2 加载 SIGSEGV 十次点火链 + 五条修法）**
4. `HANDOFF.md` → 第 6 章（Step 0–9 操作指导，照抄即可执行）
5. `HANDOFF.md` → **第 18 章（接手前 30 分钟检查清单）** ← 逐条命令 + 预期输出

### ⏱ 1 小时 —— 要复现最好结果
6. `HANDOFF.md` → **第 11 章（最好结果完整复现配方：7 个锚点 + 全参数）**
7. `HANDOFF.md` → 第 15 章（锚点对拍判定：什么算"命中"）
8. `C:\EpiPrev\results\split_locks.json`（接线锚点原值：0.6760018214936248 / 0.7685676670055543 / 0.9914327248993154）
9. `C:\EpiPrev\REPRO_PARAMS.json` → `anchors` / `hyperparameters` / `splits`

### ⏱ 2 小时 —— 要改代码/换环境
10. `C:\EpiPrev\REBUILD_SPEC.md`（技术契约）
11. `C:\EpiPrev\code\extract_peds_embeds.py`（卡点所在，重点看 `load_esm2` tier0b ~221–305 行）
12. `C:\EpiPrev\results\audit_R1_extract_peds_embeds.md` + `audit_ext_external_embeds.md`
13. `C:\EpiPrev\REPRO_PARAMS.json` → `known_issues` / `environment` / `pipeline`

### ⏱ 半天 —— 要写论文/投稿
14. `HANDOFF.md` → **第 19 章（必引文献总表 20 条 + BibTeX + §19.7 编号顺序 + Data Availability 模板）**
15. `HANDOFF.md` → **第 10 章（数据溯源：在哪下 / 原始归档 vs 实际下载源）**
16. `HANDOFF.md` → 第 16 章（环境隔离与污染源清除）
17. `C:\EpiPrev\results\external_eval_protocol_draft.md`（外部验证协议）

### ⏱ 交接前最后一步
18. 跑 `C:\Users\TS\.conda\envs\EpiPrev\python.exe C:\EpiPrev\code\make_data_inventory.py`
    **预期输出：`files exists=36 missing=0`** → 数据没丢，可以放心接手

---

## 十、能删 / 不能删（一句话）

| 类别 | 路径 | 判定 |
|---|---|---|
| 🔴 **永不删** | `C:\EpiPrev\`（全部：HANDOFF / SPEC / JSON / code / data / results / logs） | 项目本体 |
| 🔴 **永不删** | `C:\PLM\models\`（41.37 GiB）+ `C:\Users\TS\.cache\huggingface\hub\`（7.57 GiB） | 数据资产 |
| 🔴 **永不删** | `C:\Users\TS\WorkBuddy\2026-09-08-01-41-53\.workbuddy\memory\` + `C:\Users\TS\.workbuddy\MEMORY.md` | 记忆 |
| 🟡 **可删** | `C:\EpiPrev\gpuq\chain.lock.stale_*`（2 个）、`C:\EpiPrev\code\__pycache__\`、`C:\EpiPrev\data\smoke_*\`、`C:\EpiPrev\handoff\`、`C:\EpiPrev\outputs\` | 残留/空目录 |
| 🟡 **新环境就绪后可删** | `C:\Users\TS\.conda\envs\plm_master\`（8.17 GiB） | ⚠️ **它是全机母环境**（60+ 处脚本硬编码）。重建配方已固化于 `ENV_RECIPE.md` + `results\env_backup\`。**2026-09-15 教授指示「不了」→ 未删** |
| ⛔ **硬禁令** | `D:\`（坏道盘，零读写）、`C:\Users\TS\WorkBuddy\` 下其他项目目录、`C:\.conda\envs\12880` | 绝不触碰 |

> **删完必须执行** `Clear-RecycleBin -DriveLetter C -Force -Confirm:$false`，否则 Windows 只送回收站、磁盘空间不释放。
