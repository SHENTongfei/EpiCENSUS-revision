# -*- coding: utf-8 -*-
"""Consolidate ALL baselines + main results + ablations into one master table."""
import json, os

R = r"C:/EpiPrev/results"

def jl(p):
    return json.load(open(p)) if os.path.exists(p) else None

main_int = jl(R + "/internal_FINAL.json")         # FINAL honest grouped internal (hybrid 3-way)
fin_ext  = jl(R + "/final_p3_externals.json")     # FINAL externals (P3: pretrain->shrink-perturb->20% calib)
sk       = jl(R + "/baselines_sklearn.json")      # 8 classical baselines
bp3      = jl(R + "/baseline_bepipred3.json")     # BepiPred-3.0
mhf      = jl(R + "/baseline_mhcflurry.json")     # MHCFlurry
abl      = jl(R + "/ablation_p3.json") if jl(R + "/ablation_p3.json") else jl(R + "/ablation_scratch_protocol.json")

rows = []
def add(layer, model, auroc, mcc=None, rho=None, ef=None, note=""):
    rows.append({"layer": layer, "model": model, "AUROC": auroc, "MCC": mcc, "rho": rho, "EF@10": ef, "note": note})

# ---- OURS (final) ----
if main_int:
    g = main_int["best_metrics"]
    add("Internal-hfc", "OURS: BLM6+bio+Dolphyn-feat MLP x hybrid trees (segment-grouped)", g["AUROC"], g["MCC"], g["rho"], None,
        "honest: unseen phage segments")
fv2 = jl(R + "/final_vrc2.json")
if fv2:
    v = fv2["full"]
    add("External-VRC", "OURS: BLM-6tower concat (20%->80%) [corrected protein data]", v["AUROC"], v["MCC"], v["rho"], v["EF@10"])

# ---- OURS MyImm (final) ----
if fin_ext:
    e = fin_ext["MyImm_ensemble"]
    add("External-MyImm", "OURS: BLM-6tower concat (20%->80%)", e["AUROC"], e["MCC"], e["rho"], e["EF@10"])

# ---- named published models ----
bv2 = jl(R + "/baselines_vrc2.json")
if bp3:
    add("Internal-hfc", "BepiPred-3.0 (zero-shot)", bp3["hfc_raw"]["AUROC"], bp3["hfc_raw"]["MCC"], bp3["hfc_raw"]["rho"], bp3["hfc_raw"]["EF@10"], "Clifford 2022")
    add("External-MyImm", "BepiPred-3.0 (zero-shot)", bp3["myimm_raw"]["AUROC"], bp3["myimm_raw"]["MCC"], bp3["myimm_raw"]["rho"], bp3["myimm_raw"]["EF@10"], "Clifford 2022")
if bv2:
    b = bv2["BP3_vrc2"]
    add("External-VRC", "BepiPred-3.0 (zero-shot) [corrected]", b["AUROC"], b["MCC"], b["rho"], None, "Clifford 2022")
if mhf:
    add("Internal-hfc", "MHCFlurry-2.0 (zero-shot, 9mer max)", mhf["hfc"]["AUROC"], mhf["hfc"]["MCC"], mhf["hfc"]["rho"], mhf["hfc"]["EF@10"], "O'Donnell 2020")
    add("External-MyImm", "MHCFlurry-2.0 (zero-shot, 9mer max)", mhf["myimm"]["AUROC"], mhf["myimm"]["MCC"], mhf["myimm"]["rho"], mhf["myimm"]["EF@10"], "O'Donnell 2020")
mfv2 = jl(R + "/baseline_mhcflurry_vrc2.json")
if mfv2:
    m = mfv2["MHCFlurry_vrc2"]
    add("External-VRC", "MHCFlurry-2.0 (zero-shot, 9mer max) [corrected]", m["AUROC"], m["MCC"], m["rho"], None, "O'Donnell 2020")

# ---- classical baselines (same protocol as ours) ----
if sk:
    for r in sk:
        tag = r["tag"]
        if "internal" in tag:
            layer = "Internal-hfc"
        elif tag.endswith("VRC(comp21)"):
            layer = "External-VRC"
        else:
            layer = "External-MyImm"
        name = tag.replace("_VRC(comp21)", "").replace("_MyImm(comp21)", "").replace("_internal_5fold(comp21)", "")
        if layer == "Internal-hfc":
            # grouped-CV replacements (row-split 5-fold numbers were leaky, superseded)
            continue
        if layer == "External-VRC":
            # DNA-era VRC rows superseded by corrected-protein baselines (baselines_vrc2.json)
            continue
        add(layer, "classical: " + name, r["AUROC"], r.get("MCC"), r.get("rho"), r.get("EF@10"))
# internal honest baselines (segment-grouped CV)
drf = jl(R + "/baseline_dolphyn_rf.json")
gf = jl(R + "/internal_grouped_fix.json")
if drf:
    d = drf["DolphynRF_grouped"]
    add("Internal-hfc", "Dolphyn-RF (source paper's own model, their features)", d["AUROC"], d["MCC"], d["rho"], None, "grouped CV")
if gf:
    add("Internal-hfc", "classical: RandomForest (grouped CV)", gf["grouped_baselines"]["RF_comp21"])
    add("Internal-hfc", "classical: HistGradBoost (grouped CV)", gf["grouped_baselines"]["HGB_comp21"])
    add("Internal-hfc", "classical: Ridge-reg (grouped CV, rho)", None, None, gf["grouped_baselines"]["Ridge_rho"])
# corrected-VRC classical baselines
if bv2:
    for k, v in bv2.items():
        if k.startswith("classical_"):
            add("External-VRC", "classical: %s (corrected)" % k.replace("classical_", ""), v["AUROC"], v["MCC"], v["rho"], None)

# ---- Ridge (from protocol decision context, sklearn suite covers it) ----
json.dump(rows, open(R + "/baselines_full.json", "w"), indent=1)

# ---- master table print ----
lay_order = {"Internal-hfc": 0, "External-VRC": 1, "External-MyImm": 2}
rows.sort(key=lambda r: (lay_order[r["layer"]], -(r["AUROC"] or 0)))
print("%-14s %-42s %8s %8s %8s %8s  %s" % ("Layer", "Model", "AUROC", "MCC", "rho", "EF@10", "Note"))
print("-" * 130)
for r in rows:
    print("%-14s %-42s %8s %8s %8s %8s  %s" % (
        r["layer"], r["model"][:42],
        ("%.4f" % r["AUROC"]) if r["AUROC"] is not None else "-",
        ("%.4f" % r["MCC"]) if r.get("MCC") is not None else "-",
        ("%.4f" % r["rho"]) if r.get("rho") is not None else "-",
        ("%.2f" % r["EF@10"]) if r.get("EF@10") is not None else "-",
        r["note"][:40]))

# ---- ablation table ----
if abl:
    print("\n==== ABLATION (scratch-20%% protocol, 3 seeds) ====")
    print("%-26s %10s %6s %12s %6s" % ("Config", "VRC", "dVRC", "MyImm", "dMyImm"))
    full_key = "full_p3" if "full_p3" in abl else "full_6tower"
    full_v = abl[full_key]["VRC"]["AUROC"][0]
    full_m = abl[full_key]["MyImm"]["AUROC"][0]
    for k, v in abl.items():
        dv = v["VRC"]["AUROC"][0] - full_v
        dm = v["MyImm"]["AUROC"][0] - full_m
        print("%-26s %10.4f %+6.4f %12.4f %+6.4f" % (k, v["VRC"]["AUROC"][0], dv, v["MyImm"]["AUROC"][0], dm))

print("\nWROTE baselines_full.json with %d rows" % len(rows))
