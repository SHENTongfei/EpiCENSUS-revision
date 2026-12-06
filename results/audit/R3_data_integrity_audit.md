# R3: Data Integrity Audit
Date: 2026-09-20T15:57:05.494800

## 检查项
1. SHA-256 校验：原始数据文件是否有 checksum？
2. 上下游一致性：data_qc.py 与 build_dataset.py 产出的 n 是否一致？
3. 缺失值探针：各特征列的缺失率是否合理？
4. 标签值域：Y 的分布是否符合预期？
5. 可复现性：seed 固定后，结果是否可复现？
6. 语义级 QC 门禁 (EpiPrev 0920 教训)：文件级检查(4/5)不够——必须有代码强制门禁验证分子类型/字母表/长度域/重复率/跨集重叠，建模前 PASS (参考 EpiPrev _qc_gate.py 三档制: PASS/DISCLOSED/FAIL)。
7. 数据考古先于建模：入库前读源论文的数据集设计章节，明确每个样本单元的定义（wildtype/变体/扫描/tile），结构性泄漏由结构而生。

## 结果
[手动填写审计结论]

**Verdict**: TBD (manual review required)