# 提交前检查清单（Frontiers 修订版）

> 逐项打勾，缺一项都不要点 Submit。

---

## A. 内容一致性

- [ ] `results/revision/numbers.json` 已生成，且是唯一数字源
- [ ] Table 2 / 3 / 4 由脚本从 `numbers.json` 生成（非手敲）
- [ ] Fig3–Fig8 由脚本从 `numbers.json` 生成（非手敲）
- [ ] 全文搜索旧值，0 命中：
  `0.8608  0.831  0.786  0.629  5.50  4.82  0.8918  0.8673  0.8838  0.827`
- [ ] Abstract 的 enrichment 数值 = 重算后的 EF@10
- [ ] 正文所有 "5.5-fold" 已替换
- [ ] Fig4A 每个模型值 = Table 3 对应值
- [ ] Fig4F 各阶段值 = Table 4 / 正文
- [ ] Fig3 面板 A–J 与图注 10 条一一对应
- [ ] 所有「n=」与实际 held-out 样本数一致

## B. 图

- [ ] Fig1 重画完成（扁平矢量，无 AI 感）
- [ ] Fig2 重画完成（无 emoji，≥600 dpi）
- [ ] Fig3 面板顺序 A→J 正确（E 不再在 F 右边）
- [ ] 图注与实际面板逐条对应（删除 K/L）
- [ ] 轴标题 ≥9 pt，刻度 ≥7 pt，面板字母 ≥11 pt 加粗
- [ ] EF=1 参考线可见（1.2 pt）
- [ ] lollipop 注记可读
- [ ] 全部图 ≥600 dpi 或矢量
- [ ] Fig1/Fig2 图注写明生成方式
- [ ] 灰度打印一遍，确认仍可区分

## C. 统计

- [ ] 配对 bootstrap（2000 次）+ DeLong 结果已写入
- [ ] 每个比较都有 Δ、95% CI、p
- [ ] 多重比较已做 BH 校正（若 ≥5 个）
- [ ] 校准比例 10/20/30/40% 扫描已完成
- [ ] EF 重算通过上限断言
- [ ] 不显著的结果也写了（没有只报显著）

## D. 外部评测

- [ ] VRC2 已按抗原聚类分组重划
- [ ] MyImm 已按聚类分组（或明确写出限制）
- [ ] calibration / held-out 的 cluster 无交集（有断言记录）
- [ ] 随机 vs 分组两套数字都报
- [ ] 方法排序变化已说明

## E. 溯源与伦理

- [ ] MyImm 的 citation + accession 已写入 Methods
- [ ] MyImm 的文件名 + md5 已写入
- [ ] 「infant cohort」已按作者裁决处理
- [ ] Ethics statement 与 Frontiers 声明表**完全一致**
- [ ] Data availability 给出**现在就能访问**的仓库 URL
- [ ] 若涉及婴儿参与者表述，已删除或已获证实

## F. 参考文献

- [ ] DiscoTope-3.0 已引用（doi 10.3389/fimmu.2024.1322712）
- [ ] ProSiteHunter 已引用（doi 10.1002/advs.75931）
- [ ] BLMPred 已引用（doi 10.1016/j.csbj.2025.12.014）
- [ ] RLEAAI 已引用（doi 10.1093/bib/bbaf238）
- [ ] MultiSAAI 已引用（doi 10.1021/acs.jcim.5c01511）
- [ ] AntiFormer 已引用（doi 10.1093/bib/bbae403）
- [ ] bib 编译 0 warning（无未定义引用）
- [ ] 所有新增文献在正文中**真的被讨论**，不是只挂名

## G. 回复信

- [ ] 每条审稿意见都有对应回复（R1: 5 条；R2: 4 major + 4 minor）
- [ ] 审稿人原话逐字引用（斜体）
- [ ] 每条回复都有「Changes in the manuscript」定位（页/行/图表）
- [ ] 蓝色引用与正文蓝色文本逐字一致
- [ ] 致谢句没有重复
- [ ] 无 mistake / error / apologize / misconduct 等词
- [ ] 没有提及审稿人未指出的问题
- [ ] 结尾有仓库 URL / DOI

## H. 标色

- [ ] 正文蓝色改动 = 12 组（见 `03_color_coding_guide.md` §3）
- [ ] 静默修正全部黑色
- [ ] 回复信中的蓝色只包住「修订后原文」
- [ ] 无红色、无黄色高亮、无删除线
- [ ] 文首有颜色图例（若提交 Word/PDF）

## I. 编译与文件

- [ ] `pdflatex` 三遍，0 error
- [ ] PDF 页数、图表编号正确
- [ ] 图片路径全部可解析（无 missing figure）
- [ ] 补充材料单独编译通过
- [ ] 文件命名符合 Frontiers 要求
- [ ] 上传文件类型正确：manuscript / figures / supplementary / review-only（response letter）

## J. Frontiers 系统操作

- [ ] 登录后进入 Manuscript 2009787
- [ ] 在 Interactive Review 里逐条回复 R1/R2
- [ ] 上传修订稿（含蓝色标注）
- [ ] 上传 response letter（review-only 槽位）
- [ ] 上传更新后的图（逐张，不要一次多张）
- [ ] 重新检查 Ethics / AI-use 声明页
- [ ] 点 **Submit all comments**
- [ ] 点 **Re-submit manuscript**
- [ ] 记录提交时间与版本号

> ⚠ Frontiers 不允许用接口删除旧 supplementary 文件（已知 404）。若要替换，直接覆盖内容，不要试图删除。

---

## 最后一问

> 如果审稿人只看蓝色部分，他能不能确认「我提的每一条都被处理了」？
> 如果能 → 可以提交。
> 如果不能 → 回到 `03_color_coding_guide.md` 补标。
