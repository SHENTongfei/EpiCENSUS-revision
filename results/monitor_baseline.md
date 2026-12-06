# chain-monitor 基线（迁 C 后）v2

- 落盘时间：2026-09-10 01:40；v2 更新 2026-09-10 04:05（chief-commander 令：双路径+文件健康判据+锁审计）
- 适用战场：D 盘报废，EpiCENSUS 全项目迁 C:/EpiPrev

## 0. v2 增量（09-10 04:05）；v2.1 09-10 05:0x（chief-commander 同步）
- **v2.1 显存水位项**：RouteB 已被 lead 裁决为崩溃循环空转（rq1/rq2 秒崩重试），其显存占用为有界时间事件；
  **GPU free≥6GB = gpuq 放行水位线**（chief-commander 5 分钟级轮询 logs/vram_watchloop_5min.txt，达标自动续放行）；
  chain-monitor 将水位纳入哨兵关注项
- **同卡共存期纪律**：我方与他线任务同卡期间，冲突/挤占一律**只报不杀**（不 kill 任何进程），报 lead + chief-commander 裁决
- **双路径监控**：R1 重建版 gpuq 心跳走 SCHEDULER_LOG_DIR 契约（gpuq 注入路径，调度器 config 的 log_dir 字段，
  样例：RouteB 用 C:/WorkBuddyBigFiles/routeb/gpuq-runtime/log）；遗留路径 C:/EpiPrev/results/logs/ 并存。
  我方监控两路都盯：新任务启动时先读其 SCHEDULER_LOG_DIR，再回落 results/logs/
- **文件健康判据（SIR-9 F3）**：文件健康 = 非空白字符数（`tr -d '[:space:]' | wc -c`）；
  空白损毁文件字节数不变但内容为空——对 heartbeat/progress/manifest/JSON 产物一律做该检查
- **锁审计（04:03）**：C:/EpiPrev/gpuq/ 两代 chain.lock 持有者 PID 52508 / 45188 经 psutil 确认死亡；
  现行死锁已按纪律改名归档 chain.lock.stale_1788984128049754600_deadpid52508（禁 rm），锁槽位已清空
- **孤儿心跳清单（results/logs/，04:03 审计）**：p2(75min)、repro(76min)、smoke_extract(64min) 陈旧；
  smoke_* 系列为单次写入型（启动打一拍），陈旧≠任务死，未改名（避免干扰 dolphyn-prep 工具），仅记录
- **非我方 GPU 消费者**：RouteB gpuq 调度器 PID 19240（03:51 起，config C:/workbuddybigfiles/routeb/，
  任务 esm2/protbert/esmc 提取+G1D 训练，gpu_only 最高申请 14GB）——纳入双进程并存盯防
- **网络探测**（详见 results/probe_net_0910.txt，03:56）：1099 OPEN/10807 closed；
  经 1099 仅 baidu/github 通；**直连可达：osf.io 200、link.springer.com 303、github 200**；
  **双路全断：zenodo、huggingface.co**。下载策略含义：osf/springer/github 走直连，
  zenodo/HF 等替代口径（modelscope 等，lead 裁决）

## 1. 监控路径约定（全部 C 化）
| 项 | 路径 |
|---|---|
| 结果/日志根 | C:/EpiPrev/results/ |
| gpuq runtime | C:/EpiPrev/gpuq/（启动时 cwd 必须在此，防流浪 runtime，P15） |
| 数据根 | C:/EpiPrev/data/（迁移/重下产物） |
| 迁移过渡区 | C:/EpiPrev_migration/（disk_scan.txt、redownload_plms.log 等） |
| 解释器 | C:/Users/TS/.conda/envs/PGPR-PHYTOSHIELD/python.exe（长命令 run_in_background） |

## 2. 心跳/卡死判据（P14/P15/SIR-9 F2）
- 心跳文件：gpuq runtime logs/*.heartbeat；判据阈值 **45min 无更新 → 报警**
- heartbeat/output_stall：**1200s**；权重加载期（P14）豁免
- **防假死/假活双查哨兵**：heartbeat 文件 mtime **加** {task_id}.progress 戳双查
  - loading 期豁免 3600s；run 期 progress 戳 >900s 不动 → 报警
  - **假活识别**：心跳在跳但 progress 戳不动（keepalive 掩蔽真实进度，今晚 #18 已实证该风险）
  - keepalive 应绑定真实进度计数，不认可纯存活时间

## 3. 环境基线快照（2026-09-10 01:3x 实测）
- GPU（torch.cuda.mem_get_info，不信 nvidia-smi/NVML）：torch 2.11.0+cu128，CUDA True，
  RTX 5080 Laptop，free 14.71GiB / total 15.92GiB（used 1.21GiB，空闲）
- D 侧残留进程：**0**（psutil cmdline 匹配 d:\ / /d/ /d:/ ；唯一 epiprev 匹配为 C 侧
  net_probe.py PID 2336，属迁移网络看门狗，非残留）
- python 进程总数：8
- C 盘：Used 886.8GB / Free 53.7GB（09-09 20:30 快照；05:47 曾 194G，日掉 139G 真凶 du 排查中，
  见 C:/EpiPrev_migration/logs/disk_scan.txt）
- D 盘：ABSENT（Get-PSDrive 无 D；Test-Path D:\EpiPrev=False）

## 4. 网络基线（01:32-01:35 实测）
- 本地代理端口：**1099 OPEN**（08:32 前为 closed，端口会翻转，每次现探）；10807 closed；
  env 代理变量指向 61668（已死，陈旧）
- 1099 质量分流：baidu.com 200/1.8s（代理本身活）；**huggingface.co 000/10s、
  hf-mirror.com 000/10s（经 1099 CONNECT 隧道建立后载荷超时）** → HF 系被上游阻断，
  仅把 HTTP(S)_PROXY 改 1099 不足以恢复 HF 下载
- HF 直连：000 超时
- redownload_plms：单轮 09-09 05:47-05:49 已结束，1/4 OK（esm2_650M 本地缓存直下成功；
  esm2_3B / ankh-base / esm3-sm 全 FAILED），脚本当前未在跑；重跑需显式 -x http://127.0.0.1:1099
  （或等 HF 可达口径变化）

## 5. 报警触发线（本岗）
1. 磁盘 Free < 15GB → 立即报
2. 代理端口状态翻转（open/closed）→ 立即报（含质量分流结果）
3. 下载 DONE 或新一轮 redownload 启动/结束 → 立即报
4. GPU 任务（gpuq 三塔）启动后：45min 心跳 / 1200s output_stall / run 期 progress>900s 不动 /
   假活（心跳跳 progress 不动）→ 立即报
5. GPU 双进程并存（我方任务互斥）→ 立即报

## 6. 纪律
- 只报告不删除任何文件（个人文件安全铁律）
- 不对物理盘跑 chkdsk /f /r
- 不 kill 进程；异常取证后报 lead 裁决
- 只向 team-lead 汇报
