# -*- coding: utf-8 -*-
"""FINAL under adopted protocol P3 (AAR corrective action C2):
hfc 46k pretrain -> shrink-perturb(0.7/0.05) -> 20% target calibration (gentle)
-> 80% held-out. 5 seeds ens + single stats, full metrics.
Plus ablation suite re-run under P3 (3 seeds):
single x6, drop x6, nobio, allbio, +rank, -pretrain(scratch), naive-pretrain(no sp)."""
import os, json, time, warnings
import numpy as np
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
t0 = time.time()

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
def load_towers(base):
    return {t: zsc(ld(os.path.join(base, t, "embeddings.npz"))) for t in TOWERS}

print("loading towers...", flush=True)
Th = load_towers(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Tv = load_towers(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Tm = load_towers(r"C:/EpiPrev/data/myimm_embeddings/myimm")
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh,0.80)).astype(np.float32)
Bv = (Yv >= 0.01).astype(np.float32)
Bm = (Ym >= np.quantile(Ym,0.80)).astype(np.float32)
rng = np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)

AA="ACDEFGHIKLMNPQRSTVWY"
GROUPS={'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
def bio_feat(seqs):
    n=len(seqs); aac=np.zeros((n,20)); grp=np.zeros((n,len(GROUPS))); extra=np.zeros((n,5))
    for i,s in enumerate(seqs):
        L=max(len(s),1)
        for c in s:
            if c in AA: aac[i,AA.index(c)]+=1/L
            for gi,(gn,ch) in enumerate(GROUPS.items()):
                if c in ch: grp[i,gi]+=1/L
        extra[i,0]=L/50; extra[i,1]=sum(1 for c in s if c in'KRH')/L
        extra[i,2]=sum(1 for c in s if c in'DE')/L; extra[i,3]=sum(1 for c in s if c in'AILMFWV')/L
        extra[i,4]=sum(1 for c in s if c in'FWY')/L
    return np.concatenate([aac,grp,extra],1).astype(np.float32)

d=np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False); seqs_h=[str(s) for s in d["seqs"]]
d=np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz",allow_pickle=False); seqs_v=[str(s) for s in d["seqs"]]
d=np.load(r"C:/EpiPrev/data/myimm_sub15k.npz",allow_pickle=False); seqs_m=[str(s) for s in d["seqs"]]
Fh=bio_feat(seqs_h); Fv=bio_feat(seqs_v); Fm=bio_feat(seqs_m)
shift=np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb=shift<=np.quantile(shift,0.90)

def stack(towers_sel, bio_mode, Tt):
    F = Fh if Tt is Th else (Fv if Tt is Tv else Fm)
    X = np.concatenate([Tt[t] for t in towers_sel], 1).astype(np.float32)
    if bio_mode == "inv":  X = np.concatenate([X, F[:, kb]], 1)
    elif bio_mode == "all": X = np.concatenate([X, F], 1)
    return X

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)

def make_opt(net, lr, epochs):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    return opt, sched

def train_pre(net, X, y, epochs=250, lr=5e-4, bs=4096, rank_w=0):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        pred = net(Xt[perm])
        loss = F.binary_cross_entropy_with_logits(pred, yt[perm])
        if rank_w>0: loss = loss + rank_w*rank_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()

def train_ft(net, X, y, epochs=100, lr=1e-4, rank_w=0):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); opt.zero_grad()
        pred = net(Xt)
        loss = F.binary_cross_entropy_with_logits(pred, yt)
        if rank_w>0: loss = loss + rank_w*rank_loss(pred, yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()

def shrink_perturb(net, lam=0.7, sigma=0.05):
    with torch.no_grad():
        for p in net.parameters():
            p.mul_(lam).add_(torch.randn_like(p)*sigma)

def predict(net, X):
    net.eval()
    with torch.no_grad(): return net(torch.tensor(X, device=DEV)).cpu().numpy().ravel()

def full_metrics(y_bin, y_reg, p, tag):
    m = {"tag": tag}
    m["AUROC"] = float(roc_auc_score(y_bin.astype(int), p))
    ths = np.quantile(p, np.linspace(0.15,0.85,15))
    m["MCC"] = max(float(matthews_corrcoef(y_bin.astype(int),(p>=t).astype(int))) for t in ths)
    m["rho"] = float(spearmanr(y_reg, p)[0])
    m["R2"] = float(1-((y_reg-p)**2).sum()/max(((y_reg-y_reg.mean())**2).sum(),1e-9))
    th_y = np.quantile(y_reg, 0.90); y_top = (y_reg >= th_y).astype(int)
    o = np.argsort(-p)
    k10 = max(int(len(y_reg)*0.10),1); k20 = max(int(len(y_reg)*0.20),1)
    m["EF@10"] = float(y_top[o[:k10]].mean()/max(y_top.mean(),1e-9))
    m["EF@20"] = float(y_top[o[:k20]].mean()/max(y_top.mean(),1e-9))
    m["Prec@10"] = float(y_top[o[:k10]].mean())
    m["EA±0.05"] = float((np.abs(y_reg-np.clip(p,0,1))<=0.05).mean())
    print("%-34s AUROC=%.4f MCC=%.4f rho=%.4f EF@10=%.2f EF@20=%.2f Prec@10=%.3f" %
          (tag, m["AUROC"], m["MCC"], m["rho"], m["EF@10"], m["EF@20"], m["Prec@10"]), flush=True)
    return m

def protocol_train(net, Xh_a, X, B_c, fi, mode, sd):
    """mode: 'p3' | 'scratch' | 'naive_pre'"""
    if mode == "p3":
        train_pre(net, Xh_a, Bh)
        shrink_perturb(net, 0.7, 0.05)
        train_ft(net, X[fi], B_c[fi])
    elif mode == "naive_pre":
        train_pre(net, Xh_a, Bh)
        train_ft(net, X[fi], B_c[fi])
    elif mode == "scratch":
        train_ft(net, X[fi], B_c[fi])
    return net

# ============ 1. FINAL MAIN (P3, 5 seeds) ============
print("== FINAL MAIN (P3): externals 20%->80% (5 seeds) ==", flush=True)
Xh_s = stack(TOWERS, "inv", Th)
EXTS = {"VRC": (stack(TOWERS,"inv",Tv), Bv, Yv, ft_idx_v, test_idx_v),
        "MyImm": (stack(TOWERS,"inv",Tm), Bm, Ym, ft_idx_m, test_idx_m)}
main = {}
preds_store = {}
for ext, (X, B_c, Y_c, fi, ti) in EXTS.items():
    ps = []
    for sd in range(5):
        torch.manual_seed(sd)
        net = build_net(X.shape[1])
        protocol_train(net, Xh_s, X, B_c, fi, "p3", sd)
        ps.append(predict(net, X[ti]))
    ens = np.mean(ps, 0)
    aucs = [roc_auc_score(B_c[ti].astype(int), q) for q in ps]
    mccs = [max(float(matthews_corrcoef(B_c[ti].astype(int),(q>=t).astype(int))) for t in np.quantile(q, np.linspace(0.15,0.85,15))) for q in ps]
    main[ext+"_single"] = {"AUROC_mean": float(np.mean(aucs)), "AUROC_std": float(np.std(aucs)),
                           "MCC_mean": float(np.mean(mccs)), "MCC_std": float(np.std(mccs))}
    main[ext+"_ensemble"] = full_metrics(B_c[ti], Y_c[ti], ens, "P3_%s(20%%->80%%held)" % ext)
    preds_store[ext] = {"y": Y_c[ti], "b": B_c[ti], "ens": ens}
    np.savez(r"C:/EpiPrev/results/preds/final_p3_preds_%s.npz" % ext.lower(),
             y=Y_c[ti], b=B_c[ti], ens=ens)
json.dump(main, open(r"C:/EpiPrev/results/final_p3_externals.json","w"), indent=1)
print("WROTE final_p3_externals.json", flush=True)

# ============ 2. ABLATIONS under P3 (3 seeds) ============
print("== ABLATIONS (P3 protocol, 3 seeds) ==", flush=True)
def run_ablation(tag, towers_sel, bio_mode="inv", rank_w=0, mode="p3"):
    Xh_a = stack(towers_sel, bio_mode, Th)
    out = {}
    for ext, (B_c, Y_c, fi, ti) in {"VRC": (Bv, Yv, ft_idx_v, test_idx_v),
                                     "MyImm": (Bm, Ym, ft_idx_m, test_idx_m)}.items():
        X = stack(towers_sel, bio_mode, Tv if ext=="VRC" else Tm)
        aucs, mccs, rhos = [], [], []
        for sd in range(3):
            torch.manual_seed(sd)
            net = build_net(X.shape[1])
            protocol_train(net, Xh_a, X, B_c, fi, mode, sd)
            p = predict(net, X[ti])
            aucs.append(roc_auc_score(B_c[ti].astype(int), p))
            ths = np.quantile(p, np.linspace(0.15,0.85,15))
            mccs.append(max(float(matthews_corrcoef(B_c[ti].astype(int),(p>=t).astype(int))) for t in ths))
            rhos.append(float(spearmanr(Y_c[ti], p)[0]))
        out[ext] = {"AUROC": [float(np.mean(aucs)), float(np.std(aucs))],
                    "MCC": [float(np.mean(mccs)), float(np.std(mccs))],
                    "rho": [float(np.mean(rhos)), float(np.std(rhos))]}
    print("%-28s VRC %.4f | MyImm %.4f  (%.1f min)" %
          (tag, out["VRC"]["AUROC"][0], out["MyImm"]["AUROC"][0], (time.time()-t0)/60), flush=True)
    return out

abl = {}
abl["full_p3"] = run_ablation("full_p3", TOWERS)
for t in TOWERS:
    abl["single_"+t] = run_ablation("single_"+t, [t])
for t in TOWERS:
    abl["drop_"+t] = run_ablation("drop_"+t, [x for x in TOWERS if x != t])
abl["full_nobio"]   = run_ablation("full_nobio", TOWERS, bio_mode="none")
abl["full_allbio"]  = run_ablation("full_allbio", TOWERS, bio_mode="all")
abl["plus_rank"]    = run_ablation("plus_rank", TOWERS)
# rank during pretrain+ft both
def run_plus_rank_pre(tag="plus_rank_pre"):
    Xh_a = stack(TOWERS, "inv", Th)
    out = {}
    for ext, (B_c, Y_c, fi, ti) in {"VRC": (Bv, Yv, ft_idx_v, test_idx_v),
                                     "MyImm": (Bm, Ym, ft_idx_m, test_idx_m)}.items():
        X = stack(TOWERS, "inv", Tv if ext=="VRC" else Tm)
        aucs = []
        for sd in range(3):
            torch.manual_seed(sd)
            net = build_net(X.shape[1])
            train_pre(net, Xh_a, Bh, rank_w=0.3)
            shrink_perturb(net, 0.7, 0.05)
            train_ft(net, X[fi], B_c[fi], rank_w=0.5)
            p = predict(net, X[ti])
            aucs.append(roc_auc_score(B_c[ti].astype(int), p))
        out[ext] = {"AUROC": [float(np.mean(aucs)), float(np.std(aucs))]}
    print("%-28s VRC %.4f | MyImm %.4f  (%.1f min)" %
          (tag, out["VRC"]["AUROC"][0], out["MyImm"]["AUROC"][0], (time.time()-t0)/60), flush=True)
    return out
abl["plus_rank_pre"] = run_plus_rank_pre()
abl["minus_pretrain_scratch"] = run_ablation("minus_pretrain_scratch", TOWERS, mode="scratch")
abl["naive_pretrain_no_sp"]   = run_ablation("naive_pretrain_no_sp", TOWERS, mode="naive_pre")

json.dump(abl, open(r"C:/EpiPrev/results/ablation_p3.json","w"), indent=1)
print("WROTE ablation_p3.json (%.1f min)" % ((time.time()-t0)/60))
