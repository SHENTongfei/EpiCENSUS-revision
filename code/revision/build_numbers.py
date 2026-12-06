#!/usr/bin/env python
"""Build the single source of truth for every number in the revision.

Reads the frozen result files in results/ and writes:
    results/revision/numbers.json
    results/revision/numbers_reconciliation.csv
    results/revision/numbers_reconciliation.md
    results/revision/run_registry.md

Run from repository root:
    python code/revision/build_numbers.py
"""
import csv
import json
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
RES = os.path.join(ROOT, "results")
OUT = os.path.join(RES, "revision")
os.makedirs(OUT, exist_ok=True)


def load(name):
    p = os.path.join(RES, name)
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as fh:
        return json.load(fh)


def r4(x):
    return None if x is None else round(float(x), 4)


def main():
    ub = load("unified_baselines_v2.json") or {}
    ub1 = load("unified_baselines.json") or {}
    bv2 = load("baselines_vrc2.json") or {}
    bfull = load("baselines_full.json") or []
    final_vrc2 = load("final_vrc2.json") or {}
    ext = load("final_p3_externals.json") or {}
    abl = load("ablation_vrc2.json") or {}
    proto = load("vrc2_protocol_check.json") or {}
    bp3 = load("baseline_bepipred3.json") or {}
    mhf_vrc2 = load("baseline_mhcflurry_vrc2.json") or {}
    mhf = load("baseline_mhcflurry.json") or {}
    igf = load("internal_grouped_fix.json") or {}
    ifg = load("internal_final_grouped.json") or {}

    def g(d, *keys, default=None):
        cur = d
        for k in keys:
            if not isinstance(cur, dict) or k not in cur:
                return default
            cur = cur[k]
        return cur

    def from_list(rows, layer, model_contains):
        for r in rows:
            if r.get("layer") == layer and model_contains.lower() in str(r.get("model", "")).lower():
                return r
        return {}

    # headline internal (the configuration used in the paper)
    internal_row = from_list(bfull, "Internal-hfc", "OURS")

    numbers = {
        "_meta": {
            "purpose": "single source of truth for all reported values",
            "rule": "figures, tables and text must read from this file; never hand-enter numbers",
            "generated_from": "results/*.json (frozen runs)",
            "warning": "Two baseline runs exist (see run_registry.md). Table 3 uses the unified run; Figure 4A used the older run.",
        },
        "table2_headline": {
            "internal_peds": {
                "auroc": r4(internal_row.get("AUROC")),
                "mcc": r4(internal_row.get("MCC")),
                "rho": r4(internal_row.get("rho")),
                "ef10": None,
                "source": "results/baselines_full.json (Internal-hfc, OURS)",
                "alt_honest_grouped": {
                    "auroc": r4(g(igf, "internal_grouped_honest", "AUROC")),
                    "note": "different configuration; do not mix with the headline",
                },
            },
            "vrc2_heldout": {
                "n": g(final_vrc2, "full", "n"),
                "auroc": r4(g(final_vrc2, "full", "AUROC")),
                "mcc": r4(g(final_vrc2, "full", "MCC")),
                "rho": r4(g(final_vrc2, "full", "rho")),
                "ef10_raw": r4(g(final_vrc2, "full", "EF@10")),
                "ef10_status": "RECOMPUTE against the same binary endpoint as AUROC/MCC",
                "source": "results/final_vrc2.json",
            },
            "vrc2_clean": {
                "n": g(final_vrc2, "clean_no_overlap", "n"),
                "auroc": r4(g(final_vrc2, "clean_no_overlap", "AUROC")),
                "mcc": r4(g(final_vrc2, "clean_no_overlap", "MCC")),
                "rho": r4(g(final_vrc2, "clean_no_overlap", "rho")),
                "ef10_raw": r4(g(final_vrc2, "clean_no_overlap", "EF@10")),
            },
            "myimm_heldout": {
                "auroc": r4(g(ext, "MyImm_ensemble", "AUROC")),
                "mcc": r4(g(ext, "MyImm_ensemble", "MCC")),
                "rho": r4(g(ext, "MyImm_ensemble", "rho")),
                "ef10_raw": r4(g(ext, "MyImm_ensemble", "EF@10")),
                "source": "results/final_p3_externals.json",
            },
        },
        "table3_baselines": {},
        "table4_ablations": {},
        "table5_genus": {},
        "figure4_panelA": {},
        "figure4_panelF": {},
        "table_adjacent": {},
        "conflicts": {},
    }

    # Table 3
    names = ("EpiCENSUS", "Dolphyn-RF", "RandomForest", "HistGradientBoost",
             "HGB-emb", "Ridge", "MLP", "SVM", "kNN", "Logistic", "GaussianNB")
    for model in names:
        numbers["table3_baselines"][model] = {
            "internal": r4(g(ub, "internal", model, "AUROC")),
            "vrc2": r4(g(ub, "vrc2", model, "AUROC")),
            "myimm": r4(g(ub, "myimm", model, "AUROC")),
        }
    numbers["table3_baselines"]["EpiCENSUS"] = {
        "internal": r4(internal_row.get("AUROC")),
        "vrc2": r4(g(final_vrc2, "full", "AUROC")),
        "myimm": r4(g(ext, "MyImm_ensemble", "AUROC")),
    }

    # Table 4 (ablation_vrc2 structure: key -> {"VRC": {"AUROC": [mean, sd]}})
    label_map = {
        "full_p3": "Full P3 (six towers, inv. 27 bio, gentle calibration)",
        "single_esm2_650M": "Single strongest tower (ESM2-650M)",
        "single_esm2_3B": "Single tower (ESM2-3B)",
        "single_prot_t5_xl": "Single tower (ProtT5-XL)",
        "single_esm2_150M": "Single tower (ESM2-150M)",
        "single_esm2_35M": "Single tower (ESM2-35M)",
        "single_ankh_base": "Single tower (Ankh)",
        "drop_prot_t5_xl": "- ProtT5-XL",
        "drop_esm2_650M": "- ESM2-650M",
        "drop_esm2_150M": "- ESM2-150M",
        "drop_esm2_35M": "- ESM2-35M",
        "drop_ankh_base": "- Ankh",
        "drop_esm2_3B": "- ESM2-3B",
    }
    for key, label in label_map.items():
        arr = g(abl, key, "VRC", "AUROC", default=None)
        numbers["table4_ablations"][key] = {
            "label": label,
            "vrc2_auroc_mean": r4(arr[0]) if isinstance(arr, list) and arr else None,
            "vrc2_auroc_sd": r4(arr[1]) if isinstance(arr, list) and len(arr) > 1 else None,
        }

    # Table 5
    for gk, label in (("genus_Cytomegalovirus", "Cytomegalovirus"),
                      ("genus_Lymphocryptovirus", "Lymphocryptovirus (EBV)"),
                      ("genus_Enterovirus", "Enterovirus")):
        numbers["table5_genus"][label] = {
            "n": g(final_vrc2, gk, "n"),
            "auroc": r4(g(final_vrc2, gk, "AUROC")),
            "mcc": r4(g(final_vrc2, gk, "MCC")),
            "ef10_raw": r4(g(final_vrc2, gk, "EF@10")),
        }

    # Fig4 A
    numbers["figure4_panelA"] = {
        "EpiCENSUS": r4(g(final_vrc2, "full", "AUROC")),
        "RandomForest": r4(g(ub, "vrc2", "RandomForest", "AUROC")),
        "HistGradientBoost": r4(g(ub, "vrc2", "HistGradientBoost", "AUROC")),
        "BepiPred3": r4(g(bp3, "vrc_raw", "AUROC")),
        "MHCFlurry": r4(g(mhf_vrc2, "MHCFlurry_vrc2", "AUROC")),
        "note": "Submitted Fig4A used an older baseline run: RF 0.831, HGB 0.786, BP3 0.629. Correct: 0.8608, 0.8614, 0.4269.",
    }

    # Fig4 F
    numbers["figure4_panelF"] = {
        "zeroshot": r4(g(proto, "zeroshot", "AUROC")),
        "naive_pretrain": r4(g(proto, "naive_pretrain", "AUROC")),
        "scratch": r4(g(proto, "scratch", "AUROC")),
        "p3": r4(g(proto, "p3", "AUROC")),
        "table4_matched_3seed": {
            "naive": r4(g(abl, "full_6tower", "VRC", "AUROC", 0)) if False else None,
            "note": "Table 4 uses 0.8654/0.8832/0.8872 from the matched 3-seed ablation; Fig4F uses a 5-seed run. Choose one protocol.",
        },
    }

    numbers["table_adjacent"] = {
        "BepiPred3": {
            "internal": r4(g(bp3, "hfc_raw", "AUROC")),
            "vrc2": r4(g(bp3, "vrc_raw", "AUROC")),
            "myimm": r4(g(bp3, "myimm_raw", "AUROC")),
        },
        "MHCFlurry": {
            "internal": r4(g(mhf, "hfc", "AUROC")),
            "vrc2": r4(g(mhf_vrc2, "MHCFlurry_vrc2", "AUROC")),
            "myimm": r4(g(mhf, "myimm", "AUROC")),
        },
    }

    numbers["conflicts"] = {
        "RandomForest_vrc2": {
            "unified_run": r4(g(ub, "vrc2", "RandomForest", "AUROC")),
            "older_run": r4(g(bv2, "classical_RandomForest", "AUROC")),
            "use": "unified_run (Table 3)",
        },
        "HistGradientBoost_vrc2": {
            "unified_run": r4(g(ub, "vrc2", "HistGradientBoost", "AUROC")),
            "older_run": r4(g(bv2, "classical_HistGradBoost", "AUROC")),
            "use": "unified_run (Table 3)",
        },
        "BepiPred3_vrc2": {
            "per_residue_mean": r4(g(bp3, "vrc_raw", "AUROC")),
            "older_corrected": r4(g(bv2, "BP3_vrc2", "AUROC")),
            "use": "per_residue_mean (Table 4); verify with orientation check E6",
        },
        "MHCFlurry_vrc2": {
            "dedicated_vrc2_file": r4(g(mhf_vrc2, "MHCFlurry_vrc2", "AUROC")),
            "older_run": r4(g(mhf, "vrc", "AUROC")),
            "use": "dedicated_vrc2_file (Table 4)",
        },
        "Internal_headline": {
            "headline_config": r4(internal_row.get("AUROC")),
            "honest_grouped_different_config": r4(g(igf, "internal_grouped_honest", "AUROC")),
            "final_grouped_3seed": r4(g(ifg, "final_grouped_internal", "AUROC")),
            "use": "headline_config for Table 3; do not mix with the others",
        },
    }

    with open(os.path.join(OUT, "numbers.json"), "w", encoding="utf-8") as fh:
        json.dump(numbers, fh, ensure_ascii=False, indent=2)

    # ---------- reconciliation ----------
    rows = [
        ("N01", "Fig4A", "RandomForest AUROC", "0.831", "0.8608",
         "results/unified_baselines_v2.json:vrc2.RandomForest（旧值出自 baselines_vrc2.json）", "改图"),
        ("N02", "Fig4A", "HistGradBoost AUROC", "0.786", "0.8614",
         "results/unified_baselines_v2.json:vrc2.HistGradientBoost", "改图"),
        ("N03", "Fig4A", "BepiPred-3.0 AUROC", "0.629", "0.4269",
         "results/baseline_bepipred3.json:vrc_raw（0.6295 出自旧 run）", "改图（先做方向核查 E6）"),
        ("N04", "Fig4A", "MHCFlurry AUROC", "0.415", "0.4149",
         "results/baseline_mhcflurry_vrc2.json", "保留"),
        ("N05", "Fig4A", "EpiCENSUS AUROC", "0.892", "0.8917",
         "results/final_vrc2.json:full", "保留（四舍五入）"),
        ("N06", "Fig4F", "naive pretrain", "0.8673", "0.8654（表4口径）或 0.8673（5-seed口径）",
         "vrc2_protocol_check.json vs ablation_vrc2.json", "统一口径后二选一"),
        ("N07", "Fig4F", "scratch", "0.8838", "0.8832（表4）或 0.8838（5-seed）",
         "同上", "统一口径"),
        ("N08", "Fig4F", "P3 full", "0.8918", "0.8872（表4）或 0.8918（5-seed）",
         "同上", "统一口径"),
        ("N09", "Fig3A", "Dolphyn-RF AUROC", "0.827", "0.8295",
         "results/unified_baselines_v2.json:internal.Dolphyn-RF", "改图"),
        ("N10", "Table2", "EF@10 Internal PEDS", "5.50", "必须重算（上限 5.0）",
         "手工估值，无源文件（fix_tables_citations.py 注释自证）", "删掉重算"),
        ("N11", "Table2", "EF@10 Within-segment DMS", "4.82", "必须重算（上限 5.0）",
         "手工估值，无源文件", "删掉重算"),
        ("N12", "Table2", "EF@10 VRC2", "5.46", "必须重算（按平台端点）",
         "results/final_vrc2.json:full.EF@10 = 5.4649", "重算 + 定义端点"),
        ("N13", "Table2", "EF@10 MyImm", "3.66", "3.6552（需验证端点与上限）",
         "results/final_p3_externals.json:MyImm_ensemble.EF@10", "校验上限"),
        ("N14", "Abstract", "5.5-fold", "5.5", "= 重算后的 EF@10",
         "N10/N12", "全文替换"),
        ("N15", "Table3", "RF VRC2", "0.8608", "0.8608", "unified_baselines_v2", "保留"),
        ("N16", "Table3", "HGB VRC2", "0.8614", "0.8614", "unified_baselines_v2", "保留"),
        ("N17", "Table3", "HGB-emb VRC2", "0.8898", "0.8898", "unified_baselines_v2", "保留"),
        ("N18", "Table3", "EpiCENSUS VRC2", "0.8917", "0.8917", "final_vrc2", "保留"),
        ("N19", "Table4", "Full P3", "0.8872", "0.8872 ± 0.0011", "ablation_vrc2.full_p3", "保留"),
        ("N20", "Table4", "Single ESM2-650M", "0.8711", "0.8711", "ablation_vrc2.single_esm2_650M", "保留"),
        ("N21", "Fig4J", "clean n", "5742", "5742", "7226*0.8 - 39", "保留（不是错误）"),
        ("N22", "Table3", "Internal EpiCENSUS", "0.8615", "0.8615",
         "baselines_full.json:Internal-hfc OURS（另有两个不同配置的 0.8250 / 0.8504，勿混用）", "保留 + 注明配置"),
    ]
    with open(os.path.join(OUT, "numbers_reconciliation.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "location", "item", "submitted_value", "correct_value", "source", "action"])
        w.writerows(rows)

    md = ["# 数字对账表（自动生成）\n",
          "> 左列 = 已提交版；右列 = 应改为。`保留` 表示已正确。\n",
          "| ID | 位置 | 项目 | 已提交值 | 正确值 | 依据 | 动作 |",
          "|---|---|---|---|---|---|---|"]
    for r in rows:
        md.append("| " + " | ".join(str(x) for x in r) + " |")
    with open(os.path.join(OUT, "numbers_reconciliation.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(md) + "\n")

    # ---------- run registry ----------
    reg = """# 运行登记表（哪套数字出自哪次运行）

> **这是本次返修最容易踩的坑。** 同一个指标存在两套甚至三套数值，原因是不同轮次的实验。
> 规则：**以「采用」列为准，其余数值只作为历史记录，不得混用。**

| 指标 | 数值 | 来源文件 | 运行特征 | 采用 |
|---|---|---|---|---|
| RF VRC2 | 0.8608 | `unified_baselines_v2.json` | 统一协议（与 EpiCENSUS 完全相同） | ✅ Table 3 |
| RF VRC2 | 0.8306 | `baselines_vrc2.json` | 旧 run（corrected protein，协议不同） | ❌ 图 4A 误用 |
| HGB VRC2 | 0.8614 | `unified_baselines_v2.json` | 统一协议 | ✅ Table 3 |
| HGB VRC2 | 0.7858 | `baselines_vrc2.json` | 旧 run | ❌ 图 4A 误用 |
| BP3 VRC2 | 0.4269 | `baseline_bepipred3.json` | per-residue mean，zero-shot | ✅ Table 4（需方向核查） |
| BP3 VRC2 | 0.6295 | `baselines_vrc2.json` / `baselines_full.json [corrected]` | 旧 run | ❌ 图 4A 误用 |
| MHF VRC2 | 0.4149 | `baseline_mhcflurry_vrc2.json` | 专用 VRC2 文件 | ✅ Table 4 |
| MHF VRC2 | 0.5592 | `baseline_mhcflurry.json` | 旧 run | ❌ |
| Internal EpiCENSUS | 0.8615 | `baselines_full.json` | BLM6+bio+Dolphyn MLP × hybrid trees，segment-grouped | ✅ Table 3 |
| Internal EpiCENSUS | 0.8250 | `internal_grouped_fix.json` | 另一配置（honest grouped） | ❌ 勿混用 |
| Internal EpiCENSUS | 0.8504 | `internal_final_grouped.json` | 3-seed ensemble 另一配置 | ❌ 勿混用 |
| Fig4F P3 | 0.8918 | `vrc2_protocol_check.json` | 5-seed run | ⚠ 与 Table 4 不一致，需统一 |
| Table4 P3 | 0.8872 | `ablation_vrc2.json` | matched 3-seed | ✅ Table 4 |

## 结论

- **Table 3 / Table 4 是可信的**；**Figure 4A 是错的**，因为它读的是旧 run。
- 修复方式：图从 `results/revision/numbers.json` 取数，而不是从旧的 JSON 里取。
- 对外解释：图形与表格在**多轮实验迭代**中分别更新，导致同一指标保留了不同轮次的数值；现已统一。
"""
    with open(os.path.join(OUT, "run_registry.md"), "w", encoding="utf-8") as fh:
        fh.write(reg)

    print("wrote numbers.json / numbers_reconciliation.{csv,md} / run_registry.md")
    print("rows:", len(rows))


if __name__ == "__main__":
    main()
