# -*- coding: utf-8 -*-
"""rebuild_split.py — REBUILD_SPEC §2: Dolphyn split 1:1 重建 + 哈希锁
Dolphyn 原语义 (dolphyn.py): wildtype 分组, random_state=1,
  train_test_split_wildtypes(test_size=0.05) -> balance_DS(1)
确定性补丁 (dolphyn_patched 语义重建): 所有 random.sample 输入先 sorted() —
  使 split 与 PYTHONHASHSEED 无关（集合迭代序不可跨进程复现，sorted 是唯一确定性等价）。
验证三关:
  1) 四把 sha256 对拍 D 盘时代已知 12-hex 前缀
  2) seed=1 RF wiring check 对拍 0.6760018214936248 / 0.7685676670055543 / 0.9914327248993154
     (X_bal 行序候选自动收敛: sorted / sample-order / df-order)
  3) 双跑确定性 assert
产物: C:/EpiPrev/results/split_locks.json
"""
import sys, os, json, time, hashlib, random
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score

ROOT = r"C:/EpiPrev/data/raw/Dolphyn-src/Dolphyn-main"
FEAT = os.path.join(ROOT, "dolphyn/trainingdata/peds_features_15mer.csv")
LAB = os.path.join(ROOT, "dolphyn/trainingdata/peds_labels_15mer.csv")
OUT = r"C:/EpiPrev/results/split_locks.json"
LOG = r"C:/EpiPrev/logs/rebuild_split.txt"
RS = 1
TEST_SIZE = 0.05

# D 盘时代权威 12-hex 前缀（split_locks.json 四把哈希, 随 D 盘消亡, 从任务上下文存证）
PREFIXES = {
    "wildtype_test_ids": "26b2720b",
    "test_row_ids": "86e8fec8",
    "train_row_ids_full": "29d84a8f",
    "train_row_ids_balanced": "4258e67d",
}
# seed=1 RF wiring 权威值（#15/#18 双重验证）
ANCHOR = {"auc_test": 0.6760018214936248,
          "auc_oob": 0.7685676670055543,
          "auc_whole": 0.9914327248993154}


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"[{time.strftime('%H:%M:%S')}] {msg}\n")
    print(msg)


def h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def idhash(ids):
    return hashlib.sha256("\n".join(sorted(ids)).encode()).hexdigest()


def split_wildtypes_sorted(index, test_size, random_state):
    """dolphyn_patched: 集合 -> sorted(list) 后再 random.sample。"""
    wt = sorted({i.split("_")[0] for i in index})
    random.seed(random_state)
    test_wt = random.sample(wt, int(test_size * len(wt)))
    train_wt = set(wt).difference(test_wt)
    test_rows = [i for i in index if i.split("_")[0] in set(test_wt)]
    train_rows = [i for i in index if i.split("_")[0] in train_wt]
    return test_wt, test_rows, train_rows


def balance_sorted(index, y, random_state):
    """dolphyn_patched balance_DS: neg 先采、pos 后采（与原码顺序一致），输入 sorted。"""
    random.seed(random_state)
    size = y.value_counts().min()
    neg = sorted(y[y == 0].index)
    pos = sorted(y[y == 1].index)
    neg_s = random.sample(neg, size)
    pos_s = random.sample(pos, size)
    return neg_s + pos_s  # 采样序（候选之一）


def wiring_check(feat, labs, ids_bal, order_name, test_rows):
    X_bal = feat.loc[ids_bal]
    y_bal = labs.loc[ids_bal]
    clf = RandomForestClassifier(n_estimators=100, n_jobs=6, random_state=RS,
                                 oob_score=True)
    clf.fit(X_bal, y_bal)
    p_test = clf.predict_proba(feat.loc[test_rows])[:, 1]
    p_whole = clf.predict_proba(feat)[:, 1]
    auc_test = roc_auc_score(labs.loc[test_rows], p_test)
    auc_oob = roc_auc_score(y_bal, clf.oob_decision_function_[:, 1])
    auc_whole = roc_auc_score(labs, p_whole)
    d = {k: abs(v - ANCHOR[k]) for k, v in
         zip(("auc_test", "auc_oob", "auc_whole"), (auc_test, auc_oob, auc_whole))}
    log(f"  order={order_name}: test={auc_test:.16f} oob={auc_oob:.16f} "
        f"whole={auc_whole:.16f} max_delta={max(d.values()):.3e}")
    return {"order": order_name, "auc_test": auc_test, "auc_oob": auc_oob,
            "auc_whole": auc_whole, "deltas": d}, max(d.values())


def main():
    log("rebuild_split start")
    feat = pd.read_csv(FEAT, index_col=0)
    labs = pd.read_csv(LAB, index_col=0)["reactivity_binary"].astype(int)
    assert len(feat) == 3456 and len(labs) == 3456
    assert list(feat.index) == list(labs.index)
    log(f"loaded {len(feat)} rows x {feat.shape[1]} features")

    index = list(feat.index)
    test_wt, test_rows, train_rows = split_wildtypes_sorted(index, TEST_SIZE, RS)
    # balance_DS 作用于 train_full 子集（initEpiPredictor 语义），neg 2144 / pos 1136 -> 1136x2=2272
    bal_sample_order = balance_sorted(train_rows, labs.loc[train_rows], RS)

    log(f"wildtype test IDs: {len(test_wt)} (expect 18)")
    log(f"test rows: {len(test_rows)} (expect 176); "
        f"train full: {len(train_rows)} (expect 3280); "
        f"balanced: {len(bal_sample_order)} (expect 2272)")
    assert len(test_wt) == 18 and len(test_rows) == 176
    assert len(train_rows) == 3280 and len(bal_sample_order) == 2272

    hashes = {
        "wildtype_test_ids": idhash(test_wt),
        "test_row_ids": idhash(test_rows),
        "train_row_ids_full": idhash(train_rows),
        "train_row_ids_balanced": idhash(bal_sample_order),
    }
    for k, pre in PREFIXES.items():
        got = hashes[k][:8]
        log(f"hash {k}: {got}... vs D-era {pre} -> {'MATCH' if got == pre else 'MISMATCH'}")

    # 行序候选收敛（balanced 行序影响 RF bootstrap -> 影响 wiring 逐位值）
    df_order = [i for i in index if i in set(bal_sample_order)]
    candidates = [("sorted", sorted(bal_sample_order)),
                  ("sample_order", bal_sample_order),
                  ("df_order", df_order)]
    wiring = None
    best = None
    for name, ids in candidates:
        res, maxd = wiring_check(feat, labs, ids, name, test_rows)
        if best is None or maxd < best[1]:
            best = (name, ids, res, maxd)
        if maxd <= 1e-6:
            wiring = res
            log(f"  order '{name}' HIT anchor (delta<=1e-6)")
            break
    if wiring is None:
        name, ids, res, maxd = best
        wiring = res
        log(f"  no candidate within 1e-6; best={name} max_delta={maxd:.3e} (honest record)")
    chosen_ids = best[1]

    # 双跑确定性: 重跑 split 函数得同一哈希
    test_wt2, test_rows2, train_rows2 = split_wildtypes_sorted(index, TEST_SIZE, RS)
    bal2 = balance_sorted(train_rows, labs.loc[train_rows], RS)
    assert test_wt2 == test_wt and test_rows2 == test_rows and train_rows2 == train_rows
    assert sorted(bal2) == sorted(bal_sample_order)
    log("double-run determinism: PASS")

    payload = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "spec": "REBUILD_SPEC.md §2 (Dolphyn split 1:1, wildtype grouping, rs=1)",
        "source": {"features": FEAT, "labels": LAB},
        "semantics": "dolphyn_patched: random.sample inputs sorted(); "
                     "balance_DS neg-first-then-pos; rs=1 re-seeded per call",
        "balanced_row_order": wiring["order"],
        "counts": {"test_wt": len(test_wt), "test_rows": len(test_rows),
                    "train_full": len(train_rows), "balanced": len(chosen_ids)},
        "hashes": hashes,
        "d_era_prefix_check": {k: (hashes[k][:8] == v) for k, v in PREFIXES.items()},
        "frozen_id_lists": {
            "wildtype_test_ids": test_wt,
            "test_row_ids": test_rows,
            "train_row_ids_full": train_rows,
            "train_row_ids_balanced": chosen_ids,
        },
        "wiring_check_seed1": wiring,
        "determinism_double_run": True,
    }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    log(f"written -> {OUT}")
    log("rebuild_split DONE")


if __name__ == "__main__":
    main()
