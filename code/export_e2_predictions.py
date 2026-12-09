# -*- coding: utf-8 -*-
"""Export EpiCENSUS revision per-sample predictions.

Outputs (under C:/EpiPrev/revision_repo/results/preds/):
  1) e2_paired_p3_scratch.npz : held-out P3 vs scratch logits for VRC2 and MyImm
  2) e2_tower_ladder.npz      : held-out P3 logits for cumulative 1-6 tower models

Protocol follows C:/EpiPrev/code/_ablation_vrc2.py and _final_p3.py:
  P3      = HFC pretrain(250 ep) -> shrink_perturb(0.7, 0.05) -> target 20% FT(100 ep)
  scratch = target 20% FT(100 ep) from random init
  ensemble = mean of raw logits over seeds 0,1,2 (AUROC invariant to sigmoid).
Bio features: domain-invariant 27-dim selected from HFC vs VRC2 shift (top 90% kept).
"""
import argparse
import os
import time
import warnings

import numpy as np
from sklearn.metrics import roc_auc_score
import torch
import torch.nn as nn
import torch.nn.functional as F

warnings.filterwarnings("ignore")

DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
OUT_DIR = r"C:/EpiPrev/revision_repo/results/preds"

TOWERS = ["prot_t5_xl", "esm2_650M", "esm2_150M", "esm2_35M", "ankh_base", "esm2_3B"]
# Explicit cumulative order requested by the revision task (t1=esm2_3B ... t6=all six).
LADDER_ORDER = ["esm2_3B", "esm2_650M", "prot_t5_xl", "ankh_base", "esm2_35M", "esm2_150M"]

AA = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {"hydro": "AILMFWV", "polar": "NQST", "pos": "KRH", "neg": "DE", "arom": "FWY"}


def ld(path):
    return np.asarray(np.load(path, allow_pickle=False)["arr"], dtype=np.float32)


def zsc(x):
    return ((x - x.mean(0)) / (x.std(0) + 1e-8)).astype(np.float32)


def load_towers(base):
    return {t: zsc(ld(os.path.join(base, t, "embeddings.npz"))) for t in TOWERS}


def bio_feat(seqs):
    n = len(seqs)
    aac = np.zeros((n, 20), dtype=np.float32)
    grp = np.zeros((n, len(GROUPS)), dtype=np.float32)
    extra = np.zeros((n, 5), dtype=np.float32)
    for i, s in enumerate(seqs):
        L = max(len(s), 1)
        for c in s:
            if c in AA:
                aac[i, AA.index(c)] += 1.0 / L
            for gi, ch in enumerate(GROUPS.values()):
                if c in ch:
                    grp[i, gi] += 1.0 / L
        extra[i, 0] = L / 50.0
        extra[i, 1] = sum(1 for c in s if c in "KRH") / L
        extra[i, 2] = sum(1 for c in s if c in "DE") / L
        extra[i, 3] = sum(1 for c in s if c in "AILMFWV") / L
        extra[i, 4] = sum(1 for c in s if c in "FWY") / L
    return np.concatenate([aac, grp, extra], axis=1).astype(np.float32)


def stack(sel, towers, feat, kb):
    x = np.concatenate([towers[t] for t in sel], axis=1).astype(np.float32)
    return np.concatenate([x, feat[:, kb]], axis=1).astype(np.float32)


def build_net(d_in):
    return nn.Sequential(
        nn.Linear(d_in, 256), nn.ReLU(), nn.Dropout(0.35),
        nn.Linear(256, 128), nn.ReLU(), nn.Dropout(0.35 * 0.5),
        nn.Linear(128, 64), nn.ReLU(), nn.Linear(64, 1),
    ).to(DEV)


def make_opt(net, lr, epochs):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    return opt, sched


def train_pre(net, x, y, epochs, lr=5e-4, bs=4096):
    opt, sched = make_opt(net, lr, epochs)
    xt = torch.from_numpy(x).to(DEV)
    yt = torch.from_numpy(y.astype(np.float32)).to(DEV).view(-1, 1)
    for _ in range(epochs):
        net.train()
        perm = torch.randperm(len(xt), device=DEV)[:bs]
        loss = F.binary_cross_entropy_with_logits(net(xt[perm]), yt[perm])
        opt.zero_grad()
        loss.backward()
        opt.step()
        sched.step()
    net.eval()


def train_ft(net, x, y, epochs, lr=1e-4):
    opt, sched = make_opt(net, lr, epochs)
    xt = torch.from_numpy(x).to(DEV)
    yt = torch.from_numpy(y.astype(np.float32)).to(DEV).view(-1, 1)
    for _ in range(epochs):
        net.train()
        opt.zero_grad()
        pred = net(xt)
        loss = F.binary_cross_entropy_with_logits(pred, yt)
        loss.backward()
        opt.step()
        sched.step()
    net.eval()


def shrink_perturb(net, lam=0.7, sigma=0.05):
    with torch.no_grad():
        for p in net.parameters():
            p.mul_(lam).add_(torch.randn_like(p) * sigma)


def predict(net, x):
    net.eval()
    with torch.no_grad():
        return net(torch.from_numpy(x).to(DEV)).cpu().numpy().ravel().astype(np.float32)


def get_rng_state():
    state = {"cpu": torch.get_rng_state().clone()}
    if torch.cuda.is_available():
        state["cuda"] = torch.cuda.get_rng_state().clone()
    return state


def set_rng_state(state):
    torch.set_rng_state(state["cpu"])
    if "cuda" in state:
        torch.cuda.set_rng_state(state["cuda"])


def auc(y_bin, pred):
    return float(roc_auc_score(y_bin.astype(int), pred))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--smoke", action="store_true", help="short epochs, one seed, no file writing")
    ap.add_argument("--pre-epochs", type=int, default=250)
    ap.add_argument("--ft-epochs", type=int, default=100)
    ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--only", default="", help="comma-separated benchmark subset; implies no writing")
    args = ap.parse_args()

    pre_epochs = 2 if args.smoke else args.pre_epochs
    ft_epochs = 1 if args.smoke else args.ft_epochs
    seeds = [0] if args.smoke else [int(s) for s in args.seeds.split(",") if s.strip()]
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    t_start = time.time()
    print("device=%s pre_epochs=%d ft_epochs=%d seeds=%s smoke=%s" %
          (DEV, pre_epochs, ft_epochs, seeds, args.smoke), flush=True)

    print("loading embeddings and labels...", flush=True)
    th = load_towers(r"C:/EpiPrev/data/hfc_embeddings/hfc")
    tv = load_towers(r"C:/EpiPrev/data/vrc2_embeddings/vrc2")
    tm = load_towers(r"C:/EpiPrev/data/myimm_embeddings/myimm")

    dh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
    dv = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)
    dm = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)

    yh = np.asarray(dh["Y"], dtype=np.float32)
    yv = np.asarray(dv["Y"], dtype=np.float32)
    ym = np.asarray(dm["Y"], dtype=np.float32)
    bh = (yh >= np.quantile(yh, 0.80)).astype(np.float32)
    bv = (yv >= 0.01).astype(np.float32)
    bm = (ym >= np.quantile(ym, 0.80)).astype(np.float32)

    # Same sequential split construction as _final_p3.py / _ablation_suite.py.
    rng = np.random.RandomState(42)
    fi_v = rng.choice(len(yv), int(0.2 * len(yv)), replace=False)
    ti_v = np.setdiff1d(np.arange(len(yv)), fi_v)
    fi_m = rng.choice(len(ym), int(0.2 * len(ym)), replace=False)
    ti_m = np.setdiff1d(np.arange(len(ym)), fi_m)
    assert len(yv) == 7226 and len(ti_v) == 5781
    assert len(ym) == 15000 and len(ti_m) == 12000

    fh = bio_feat([str(s) for s in dh["seqs"]])
    fv = bio_feat([str(s) for s in dv["seqs"]])
    shift = np.abs(fh.mean(0) - fv.mean(0)) / (fh.std(0) + fv.std(0) + 1e-8)
    kb = shift <= np.quantile(shift, 0.90)
    print("data ready: VRC2 n=%d held=%d | MyImm n=%d held=%d | invariant bio dims=%d" %
          (len(yv), len(ti_v), len(ym), len(ti_m), int(kb.sum())), flush=True)

    data = {
        "vrc2": {"towers": tv, "feat": fv, "b": bv, "fi": fi_v, "ti": ti_v},
        "myimm": {"towers": tm, "feat": bio_feat([str(s) for s in dm["seqs"]]),
                  "b": bm, "fi": fi_m, "ti": ti_m},
    }

    def run_config(tag, sel, mode):
        xh = stack(sel, th, fh, kb)
        xv = stack(sel, tv, fv, kb)
        xm = stack(sel, tm, data["myimm"]["feat"], kb)
        xt = {"vrc2": xv, "myimm": xm}
        out = {}
        print("[%s] start mode=%s towers=%s dim=%d" %
              (tag, mode, ",".join(sel), xh.shape[1]), flush=True)
        for sd in seeds:
            if mode == "p3":
                torch.manual_seed(sd)
                net = build_net(xh.shape[1])
                train_pre(net, xh, bh, pre_epochs)
                rng_after_pre = get_rng_state()
                pretrained_sd = {k: v.detach().clone() for k, v in net.state_dict().items()}
                pred_list = {"vrc2": [], "myimm": []}
                for ext in ("vrc2", "myimm"):
                    set_rng_state(rng_after_pre)
                    net.load_state_dict(pretrained_sd)
                    shrink_perturb(net)
                    train_ft(net, xt[ext][data[ext]["fi"]],
                             data[ext]["b"][data[ext]["fi"]], ft_epochs)
                    pred_list[ext].append(predict(net, xt[ext][data[ext]["ti"]]))
                del net
            elif mode == "scratch":
                pred_list = {"vrc2": [], "myimm": []}
                for ext in ("vrc2", "myimm"):
                    torch.manual_seed(sd)
                    net = build_net(xh.shape[1])
                    train_ft(net, xt[ext][data[ext]["fi"]],
                             data[ext]["b"][data[ext]["fi"]], ft_epochs)
                    pred_list[ext].append(predict(net, xt[ext][data[ext]["ti"]]))
                    del net
            else:
                raise ValueError("unknown mode: %s" % mode)
            for ext in ("vrc2", "myimm"):
                out.setdefault(ext, []).append(pred_list[ext][0])

        ens = {ext: np.mean(np.stack(out[ext], axis=0), axis=0).astype(np.float32)
               for ext in ("vrc2", "myimm")}
        a_v = auc(bv[ti_v], ens["vrc2"])
        a_m = auc(bm[ti_m], ens["myimm"])
        print("[%s] VRC2 AUROC=%.4f | MyImm AUROC=%.4f (%.1f min)" %
              (tag, a_v, a_m, (time.time() - t_start) / 60.0), flush=True)
        del xh, xv, xm, xt
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        return ens

    # Paired file: full-tower P3 and scratch.
    full_p3 = None
    full_scratch = None
    if not only or "full_p3" in only:
        full_p3 = run_config("full_p3", TOWERS, "p3")
    if not only or "full_scratch" in only:
        full_scratch = run_config("full_scratch", TOWERS, "scratch")

    # Ladder file: t6 is the full-tower P3 model (reused exactly).
    ladder = {}
    for k in range(1, 6):
        if not only or ("ladder_t%d" % k) in only:
            ladder["t%d" % k] = run_config("ladder_t%d" % k, LADDER_ORDER[:k], "p3")
    if "ladder_t6" in only and full_p3 is None:
        full_p3 = run_config("full_p3", TOWERS, "p3")
    if full_p3 is not None:
        ladder["t6"] = full_p3

    if args.smoke or only:
        print("benchmark/smoke complete; no files written.", flush=True)
        return

    os.makedirs(OUT_DIR, exist_ok=True)
    ids_v = np.array(["vrc2_%d" % int(i) for i in ti_v])
    ids_m = np.array(["myimm_%d" % int(i) for i in ti_m])

    paired_path = os.path.join(OUT_DIR, "e2_paired_p3_scratch.npz")
    np.savez(
        paired_path,
        vrc2_ids=ids_v, vrc2_y_true=yv[ti_v].astype(np.float32),
        vrc2_y_bin=bv[ti_v].astype(np.float32),
        vrc2_p3=full_p3["vrc2"], vrc2_scratch=full_scratch["vrc2"],
        myimm_ids=ids_m, myimm_y_true=ym[ti_m].astype(np.float32),
        myimm_y_bin=bm[ti_m].astype(np.float32),
        myimm_p3=full_p3["myimm"], myimm_scratch=full_scratch["myimm"],
    )
    print("WROTE %s" % paired_path, flush=True)

    ladder_path = os.path.join(OUT_DIR, "e2_tower_ladder.npz")
    save_dict = {
        "vrc2_ids": ids_v, "vrc2_y_true": yv[ti_v].astype(np.float32),
        "vrc2_y_bin": bv[ti_v].astype(np.float32),
        "myimm_ids": ids_m, "myimm_y_true": ym[ti_m].astype(np.float32),
        "myimm_y_bin": bm[ti_m].astype(np.float32),
    }
    for ext in ("vrc2", "myimm"):
        for k in range(1, 7):
            save_dict["%s_t%d" % (ext, k)] = ladder["t%d" % k][ext]
    np.savez(ladder_path, **save_dict)
    print("WROTE %s" % ladder_path, flush=True)
    print("ALL DONE (%.1f min)" % ((time.time() - t_start) / 60.0), flush=True)


if __name__ == "__main__":
    main()
