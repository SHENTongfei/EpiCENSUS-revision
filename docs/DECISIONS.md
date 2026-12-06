# 待作者决策记录（DECISIONS）

> 接手者在这里记录需要作者拍板的事项。每项写：问题 / 选项 / 当前倾向 / 作者答复 / 影响范围。
> **未获答复前，相关工作流暂停，不要带着假设往下做。**

---

## D-001 MyImm 的队列描述（**阻断 R2-3**）

| 项 | 内容 |
|---|---|
| 问题 | 稿件称 MyImm 为 "infant cohort" 并据此提出 "cross-age-group replication"；但 OSF `6ht43` 与 Kelley et al. 2023 均无法支持该描述 |
| 证据 | `docs/08_provenance_and_ethics.md` §1–2 |
| 选项 | 1）降级描述（删 "infant"，改 "separate cohort / different assay format"）；2）联系数据提供者 jaltin@tgen.org 确认；3）提供其他来源 |
| 当前倾向 | **选项 1**（可核验、改动最小） |
| 作者答复 | ⬜ 未答复 |
| 影响 | Methods 队列段、Results 小标题、Fig5 图注、Discussion（母传抗体段）、Abstract |

---

## D-002 伦理声明口径

| 项 | 内容 |
|---|---|
| 问题 | 正文写 IRB 批准 + 婴儿参与者知情同意；Frontiers 声明表写 "no human studies" |
| 选项 | A）二次分析公开去标识数据（推荐）；B）确有新采集，补 IRB 编号 |
| 当前倾向 | **选项 A** |
| 作者答复 | ⬜ 未答复 |
| 影响 | Ethics statement、Frontiers 声明表、Data availability |

---

## D-003 仓库公开性

| 项 | 内容 |
|---|---|
| 问题 | 当前 GitHub 仓库为 **private**；审稿人需要能访问 Data availability 里的链接 |
| 选项 | 1）保持 private，仅在回复信中说明「available upon request」；2）转为 public；3）保持 private + 同步到 Zenodo 并在接收后给 DOI |
| 当前倾向 | **选项 3**（审稿期 private，接收后 Zenodo DOI）；或按 Frontiers 要求改为 public |
| 作者答复 | ⬜ 未答复 |
| 影响 | Data availability、回复信结尾 |

---

## D-004 Fig4F 采用哪套口径

| 项 | 内容 |
|---|---|
| 问题 | Fig4F 用水 0.8673/0.8838/0.8918（5-seed run）；Table 4 用 0.8654/0.8832/0.8872（matched 3-seed） |
| 选项 | 1）统一为 3-seed（与正文 "matched three-seed" 一致）；2）统一为 5-seed（需改正文措辞） |
| 当前倾向 | **选项 1** |
| 作者答复 | ⬜ 未答复（也可由接手者按一致性原则自定，并记录） |
| 影响 | Fig4F、Table 4、Results 相关句 |

---

## D-005 27 维理化块：保留还是删除

| 项 | 内容 |
|---|---|
| 问题 | 去掉只损失 0.0001 AUROC；审稿人问是否可删 |
| 选项 | 1）保留，但理由改为「可解释性/不随 PLM 漂移的物理锚点」；2）删除并重跑主表（成本高） |
| 当前倾向 | **选项 1** |
| 作者答复 | ⬜ 未答复 |
| 影响 | Methods 2.3、Discussion、Table 4 |

---

## D-006 BepiPred-3.0 分数方向

| 项 | 内容 |
|---|---|
| 问题 | VRC2 AUROC 0.4269、MyImm 0.3440，低于随机；疑似方向/极性反了 |
| 选项 | 1）核查后如确为反向，报告两个方向并用正确方向重报；2）维持现状但加说明 |
| 当前倾向 | **先做 E6 核查再定** |
| 作者答复 | ⬜ 待接手者核查结果 |
| 影响 | Table 4、Fig4A、Results 中关于 BP3 的两段解释 |
