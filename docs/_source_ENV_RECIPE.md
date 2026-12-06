# EpiCENSUS / EpiPrev —— 运行环境「重建配方」

> **用途**：删除旧环境 `plm_master` 之前先固化重建配方。**有了本文档，环境随时可以从零重建，删了不怕。**
> **生成时间**：2026-09-15 21:45（从 `plm_master` 实测导出，非手抄）
> **备份目录**：`C:\EpiPrev\results\env_backup\`

---

## 一、这个环境到底是什么（先说清性质）

| 项 | 值 |
|---|---|
| 路径 | `C:\Users\TS\.conda\envs\plm_master\` |
| 类型 | **纯 pip 环境（venv 风格）** —— `conda-meta\` 目录**不存在**，所以**不能用 `conda env export` 重建**，唯一权威配方是 `pip freeze` |
| Python | `3.11.15`（Anaconda Inc. packaged, MSC v.1942 64bit） |
| 解释器 | `C:\Users\TS\.conda\envs\plm_master\python.exe` |
| 包数量 | **287 个**（`pip freeze` 行数） |

## 二、运行时指纹（新环境必须逐项对齐）

| 组件 | 版本 | 为什么关键 |
|---|---|---|
| **torch** | **2.11.0+cu128** | 直接决定 esm2 加载路径能否走通（§5 卡点） |
| **CUDA** | **12.8**（`cuda_available=True`） | RTX 5080 Laptop（sm_120）必须 cu128 |
| cudnn | 91900 | |
| GPU | NVIDIA GeForce RTX 5080 Laptop GPU | |
| **esm**（ESM SDK） | **3.2.1** | 三塔模型加载器 |
| **safetensors** | **0.8.0** | `.bin`→safetensors 迁移方案（IGNITE9 首选修法）依赖它 |
| transformers | 4.48.1 | |
| einops | 0.8.2 | ESM3 需要 |
| numpy | 1.26.4 | |
| pandas | 2.3.3 | |
| scipy | 1.17.1 | |
| scikit-learn | **1.9.0** | 基线 RF/MLP |
| xgboost | 3.2.0 | 备用 |
| biotite | 1.6.0 | |
| matplotlib | 3.11.0 | |
| biopython (Bio) | 1.87 | |
| huggingface_hub | 0.36.2 | |
| ✗ lightgbm / catboost | 未安装 | 如有需要另装 |

## 三、重建步骤（三步，10 分钟）

```powershell
# ── 步骤 1：建新 venv（必须 Python 3.11）
<新 Python3.11 的路径> -m venv <新环境路径>
#   例：C:\Users\TS\.conda\envs\<新env名>\

# ── 步骤 2：装回全部 287 个包
<新环境>\Scripts\python.exe -m pip install -r C:\EpiPrev\results\env_backup\plm_master_pip_freeze.txt
#   ⚠️ torch 2.11.0+cu128 需从 PyTorch 官方 cu128 源装（pip freeze 里的版本号可直接命中）
#   ⚠️ 若走国内镜像导致 torch 版本不符，单独重装 torch：
#      pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128

# ── 步骤 3：放回 sitecustomize.py（★ 最容易漏、漏了 ESM3 必炸）
copy C:\EpiPrev\results\env_backup\sitecustomize.py <新环境>\Lib\site-packages\sitecustomize.py
```

## 四、★ 四个「非 pip」的关键点（漏一个都跑不起来）

| # | 事项 | 做法 |
|---|---|---|
| 1 | **sitecustomize.py 本地路由补丁** | 已备份至 `C:\EpiPrev\results\env_backup\sitecustomize.py`（1,628 B），必须复制到新环境 `Lib\site-packages\`。它负责把 ESM3 的 `data_root` 指到 `C:/PLM/models/esm3_sm` |
| 2 | **权重不在环境里** | 塔 1 `C:\PLM\models\esm2_3B`（15.87 GiB）／塔 3 `C:\PLM\models\esm3_sm`（5.11 GiB）／塔 2 ESMC-600M 在 `C:\Users\TS\.cache\huggingface\hub\models--EvolutionaryScale--esmc-600m-2024-12`。**删环境不会碰这些** |
| 3 | **强制离线** | 所有命令都要带 `HF_HUB_OFFLINE=1`（零下载铁律） |
| 4 | **禁用自杀开关** | **禁止设** `DSR_DISABLE_ESM_LOCAL_PATCH=1`（设了补丁失效 → ESM3/ESMC 找不到本地权重） |

## 五、重建后验收（四道闸）

```powershell
$PY = "<新环境>\Scripts\python.exe"

# 闸 1 — 运行时指纹逐项对齐
& $PY -c "import torch,esm,safetensors,sklearn;print(torch.__version__, torch.cuda.is_available(), esm.__version__, safetensors.__version__, sklearn.__version__)"
#   期望：2.11.0+cu128 True 3.2.1 0.8.0 1.9.0

# 闸 2 — sitecustomize 生效（能解析本地 ESM 根）
& $PY -c "import sitecustomize; print('sitecustomize OK')"
& $PY C:\EpiPrev\code\esm_local_roots.py

# 闸 3 — 权重可见
& $PY -c "from esm.pretrained import ESM3, ESMC; print('ESM3/ESMC import OK')"

# 闸 4 — 项目自检（数据没丢 + 脚本能跑）
& $PY C:\EpiPrev\code\make_data_inventory.py
#   期望：files exists=36 missing=0
```

> 四道闸全过 → 新环境可用 → **旧环境才可以安全删除**。

## 六、备份清单（已落盘）

| 文件 | 字节 | 内容 |
|---|---|---|
| `C:\EpiPrev\results\env_backup\plm_master_pip_freeze.txt` | 12,480 | **287 个包的精确定版本（唯一权威配方）** |
| `C:\EpiPrev\results\env_backup\plm_master_pip_list.json` | 12,841 | 同上，JSON 结构化 |
| `C:\EpiPrev\results\env_backup\plm_master_runtime_fingerprint.json` | 625 | Python/torch/CUDA/esm 等指纹 |
| `C:\EpiPrev\results\env_backup\sitecustomize.py` | 1,628 | ★ 本地 ESM 路由补丁 |
| `C:\EpiPrev\results\env_backup\ENV_BACKUP_REPORT.json` | — | 备份总报告（含备胎环境存在性） |

## 七、备胎环境

| 路径 | 状态 |
|---|---|
| `C:\Users\TS\.conda\envs\ribefusion_l1\python.exe` | ✅ **存在**，同栈备胎（py3.11.15 + torch 2.11.0+cu128 + esm 3.2.1 + 补丁在位） |

> **删 `plm_master` 之后、新环境建好之前**，`ribefusion_l1` 可作为临时兜底。但注意它属另一条主线，**不建议长期依赖**（换基座时记得同步改 `gpuq\*.json` 与 `code\chain_driver.py` 的 `PY_EXE`）。

## 八、删环境后必须同步改的 6 处（否则任务全跑不起来）

| 文件 | 位置 | 现值 |
|---|---|---|
| `C:\EpiPrev\code\chain_driver.py` | 第 31 行 `PY_EXE` | `C:/Users/TS/.conda/envs/plm_master/python.exe` |
| `C:\EpiPrev\gpuq\tasks_all_rebuild.json` | 5 处 | 同上 |
| `C:\EpiPrev\gpuq\tasks_scheduler_ready.json` | 2 处 | 同上 |
| `C:\EpiPrev\REBUILD_SPEC.md` | 第 4 行「解释器（唯一）」 | 同上 |
| `C:\EpiPrev\REPRO_PARAMS.json` | `environment.interpreter` + `sitecustomize.file` | 同上 |
| `C:\EpiPrev\HANDOFF.md` | §0 / §4 / §6 / §12 / §18 共 10+ 处 | 同上 |

> 建议：新环境建好后，用一条全局替换把 `plm_master` → 新环境名，再跑闸 4 验证。

---

## 九、全机环境体检（2026-09-15 21:56 实测，`os.walk` + `os.stat` 全量）

> 脚本：`C:\EpiPrev\code\env_sizes_all.py`｜结果：`C:\EpiPrev\logs\env_sizes.txt` + `env_sizes.json`
> **14 个环境 / 1,325,195 文件 / 107,470,419,137 B = 100.09 GiB**（占 C 盘 940.58 GiB 的 **10.6%**）

| 排名 | 环境 | 文件数 | GiB | 字节 | 有无 python.exe | conda-meta |
|---|---|---|---|---|---|---|
| 1 | `MicroRATING` | 98,176 | 8.17 | 8,777,612,814 | ✅ | ✗ |
| 2 | `PGPR-EFFIMATCH` | 98,147 | 8.17 | 8,772,639,141 | ✅ | ✗ |
| 3 | `SOIL-SURV` | 98,147 | 8.17 | 8,772,639,141 | ✅ | ✗ |
| 4 | `ribefusion_l1` | 98,147 | 8.17 | 8,772,639,141 | ✅ | ✗ |
| 5 | `PS2` | 98,147 | 8.17 | 8,772,639,135 | ✅ | ✗ |
| 6 | **`plm_master`（母环境）** | 98,147 | 8.17 | 8,772,639,135 | ✅ | ✗ |
| 7 | `PS` | 98,146 | 8.17 | 8,772,533,853 | ❌ **无 python.exe，已损坏** | ✗ |
| 8 | `sorf-mhc-present` | 86,652 | 7.50 | 8,057,533,420 | ✅ | ✗ |
| 9 | `uav-wpt-position` | 113,165 | 7.18 | 7,714,165,161 | ✅ | ✗ |
| 10 | `uav-wpt-alignment-II` | 112,219 | 7.16 | 7,689,574,586 | ✅ | ✗ |
| 11 | `wpt-vision-electrical-align` | 98,299 | 6.59 | 7,073,894,424 | ✅ | ✗ |
| 12 | `tcrzeroshot` | 98,149 | 6.59 | 7,072,763,688 | ✅ | ✗ |
| 13 | `sunflower-rhizo-dl` | 94,468 | 6.20 | 6,652,568,342 | ✅ | ✗ |
| 14 | `voila` | 35,186 | 1.67 | 1,796,577,156 | ✅ | **✓ 唯一真 conda env** |
| | **合计** | **1,325,195** | **100.09** | **107,470,419,137** | | |

### ★ 关键发现：7 个环境是同一个东西的克隆（57.20 GiB 冗余）

前 7 名**字节数几乎完全相同**（8,772,639,141 ×4 ／ 8,772,639,135 ×2 ／ 8,772,533,853 ×1），文件数 98,146–98,176。
→ 这是同一套 pip 环境被 `robocopy` 反复克隆的产物，**内容重复度极高**。

| 事实 | 数值 |
|---|---|
| 文件数落在 98k–99k 的"同源族" | **9 个，合计 70.37 GiB** |
| 单个体积 ≥ 8.17 GiB 的 | **7 个，合计 57.20 GiB** |
| 真正功能独立、不可替代的 | 仅 `plm_master`（母环境）+ `voila`（真 conda env） |

> **推论**：可回收空间的理论上限约 **50–60 GiB**（保留母环境 + 各项目真正在跑的 1 个副本）。但**本次不执行任何删除**（教授 2026-09-15 明确指示「不了」）。

### 删/留判据（供日后决策）

| 环境 | 建议 | 理由 |
|---|---|---|
| `plm_master` | **留** | 全机母环境，60+ 处脚本硬编码；新环境跑通四道闸前是唯一兜底 |
| `ribefusion_l1` | **留** | 同栈备胎；且属"其他 AI 软件所建" |
| `PS` | 候选删 | **已损坏**（无 python.exe），留着无用 |
| `MicroRATING` | 候选删 | 母环境的完整克隆；若对应项目已停即可删 |
| `PGPR-EFFIMATCH` / `PS2` / `SOIL-SURV` | 候选删 | 同上，均为克隆 |
| `sorf-mhc-present` / `tcrzeroshot` / `sunflower-rhizo-dl` / `uav-wpt-*` ×2 / `wpt-vision-electrical-align` | 按项目状态定 | 属各自项目环境，需逐个确认是否已停用 |
| `voila` | **留** | 唯一真正的 conda env，体量小（1.67 GiB） |

### 本机"不要碰"清单（与本项目无关但仍须遵守）
- ⛔ `D:\`（坏道外接盘）—— 零读写
- ⛔ `C:\Users\TS\WorkBuddy\` 下其他项目目录
- ⛔ `C:\.conda\envs\12880`（历史记录：非 env，属教授其他 AI 工具产物；当前 `.conda\envs` 已不见该目录）
- ⚠️ 判断链接**只能用** `os.path.isjunction` / `os.path.islink`；本机 Python 版本 ntpath 无 `isjunction`，改用 `os.readlink` 试探（非重分析点会抛 WinError 4390 = 安全）

