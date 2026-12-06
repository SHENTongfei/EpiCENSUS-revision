# -*- coding: utf-8 -*-
"""INNO fast-screen: 6 innovations × 2 seeds × VRC+MyImm externals. GPU.
1. SAM optimizer (generalization)
2. Ranking loss + temperature (directly optimizes rho)
3. SWA (stochastic weight averaging)
4. Focal regression loss (imbalance handling for skewed Y)
5. Multi-task FT (VRC+MyImm shared backbone, task-specific heads)
6. Contrastive fine-tune (SupCon on target features)
Plus: combined best (SAM + rank + SWA)."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base"]

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X - X.mean(0)) / (X.std(0) + 1e-8)).astype(np.float32)

def load_fusion(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS], 1).astype(np.float32)

Xh = load_fusion(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm = load_fusion(r"C:/EpiPrev/data/myimm_embeddings/myimm")
Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Ym = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)["Y"].astype(np.float32)

def to_logit(y):
    y = np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)
y_h = to_logit(Yh)

# bio features (same as before)
AA = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydrophobic':'AILMFWV','polar':'NQST','positive':'KRH','negative':'DE','aromatic':'FWY','sulfur':'CM'}
def bio_features(seqs):
    n=len(seqs); aac=np.zeros((n,20)); grp=np.zeros((n,6)); extra=np.zeros((n,5))
    for i,s in enumerate(seqs):
        L=max(len(s),1)
        for c in s:
            if c in AA: aac[i,AA.index(c)]+=1/L
            for gi,(gn,chars) in enumerate(GROUPS.items()):
                if c in chars: grp[i,gi]+=1/L
        extra[i,0]=L/50.0; extra[i,1]=sum(1 for c in s if c in 'KRH')/L
        extra[i,2]=sum(1 for c in s if c in 'DE')/L; extra[i,3]=sum(1 for c in s if c in 'AILMFWV')/L
        extra[i,4]=sum(1 for c in s if c in 'FWY')/L
    return np.concatenate([aac,grp,extra],1).astype(np.float32)

import numpy as np
d=np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False); seqs_h=[str(s) for s in d["seqs"]]
d=np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz",allow_pickle=False); seqs_v=[str(s) for s in d["seqs"]]
d=np.load(r"C:/EpiPrev/data/myimm_sub15k.npz",allow_pickle=False); seqs_m=[str(s) for s in d["seqs"]]
Fh=bio_features(seqs_h); Fv=bio_features(seqs_v); Fm=bio_features(seqs_m)
Xh_full=np.concatenate([Xh,Fh],1).astype(np.float32)
Xv_full=np.concatenate([Xv,Fv],1).astype(np.float32)
Xm_full=np.concatenate([Xm,Fm],1).astype(np.float32)
print("features ready: %s %s %s" % (Xh_full.shape, Xv_full.shape, Xm_full.shape))

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)

def sam_step(net, loss, opt, Xt, yt, rho=0.05):
    """SAM: two-step optimization for better generalization."""
    loss.backward()
    with torch.no_grad():
        grads = [p.grad for p in net.parameters() if p.grad is not None]
        norm = torch.sqrt(sum(g.norm()**2 for g in grads)) + 1e-8
        for p in net.parameters():
            if p.grad is not None:
                p.add_(p.grad, alpha=rho/norm)
    opt.zero_grad()
    loss2 = F.smooth_l1_loss(net(Xt), yt)
    loss2.backward()
    opt.step()
    opt.zero_grad()

def rank_loss(pred, targ, temp=0.1):
    n = min(len(pred), 1024)
    idx = torch.randperm(len(pred), device=DEV)[:n]
    p = pred[idx]; t = targ[idx]
    dp = p.unsqueeze(1) - p.unsqueeze(0)
    dt = t.unsqueeze(1) - t.unsqueeze(0)
    mask = (dt.abs() > 1e-6).float().detach()
    sign = torch.sign(dt).detach()
    return (F.relu(-sign*dp + 0.1/temp) * mask).sum() / max(mask.sum(), 1)

def swa_update(swa_net, net, alpha=0.999):
    with torch.no_grad():
        for sw, n in zip(swa_net.parameters(), net.parameters()):
            sw.mul_(alpha).add_(n, alpha=1-alpha)

def eval_p(y, p, tag):
    rho=float(spearmanr(y,p)[0])
    th=np.quantile(y,0.9); yb=(y>=th).astype(int)
    try: auc=float(roc_auc_score(yb,p))
    except: auc=0.5
    print("  %-28s rho=%.4f AUROC=%.4f" % (tag,rho,auc))
    return {"tag":tag,"rho":rho,"AUROC":auc}

rng = np.random.RandomState(42)
results = []

def run_config(tag, Xh_f, Xv_f, Xm_f, use_sam=False, use_rank=False, use_swa=False,
               rank_w=0.3, epochs_pre=200, epochs_ft=80, lr_ft=1e-4):
    """Run one config: pretrain hfc → 20% FT each external → eval."""
    ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
    test_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
    ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
    test_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)
    
    # pretrain
    nets_pre = []
    for sd in range(2):
        torch.manual_seed(sd)
        net = build_net(Xh_f.shape[1])
        opt = torch.optim.AdamW(net.parameters(), lr=6e-4, weight_decay=1e-3)
        sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs_pre)
        Xt = torch.tensor(Xh_f, device=DEV); yt = torch.tensor(y_h, dtype=torch.float32, device=DEV).view(-1,1)
        for ep in range(epochs_pre):
            if use_sam:
                opt.zero_grad()
                pred = net(Xt); loss = F.smooth_l1_loss(pred, yt)
                sam_step(net, loss, opt, Xt, yt)
            else:
                opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
            sched.step()
        if use_swa:
            swa_net = build_net(Xh_f.shape[1])
            for sw, n in zip(swa_net.parameters(), net.parameters()): sw.data.copy_(n.data)
            for _ in range(20):
                opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step()
                swa_update(swa_net, net)
            net = swa_net
        nets_pre.append(net)
    
    # per-target FT + eval
    for ext_name, X_ext, Y_ext, ft_idx, test_idx in [("VRC",Xv_f,Yv,ft_idx_v,test_v),
                                                      ("MyImm",Xm_f,Ym,ft_idx_m,test_m)]:
        X_ft = X_ext[ft_idx]; Y_ft = Y_ext[ft_idx]
        X_test = X_ext[test_idx]; Y_test = Y_ext[test_idx]
        y_ft = to_logit(Y_ft)
        ps = []
        for i, np_net in enumerate(nets_pre):
            torch.manual_seed(i)
            net = build_net(X_ext.shape[1])
            net.load_state_dict(np_net.state_dict())
            opt = torch.optim.AdamW(net.parameters(), lr=lr_ft, weight_decay=1e-3)
            sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs_ft)
            Xt = torch.tensor(X_ft, device=DEV); yt = torch.tensor(y_ft, dtype=torch.float32, device=DEV).view(-1,1)
            swa_net = build_net(X_ext.shape[1])
            for sw, n in zip(swa_net.parameters(), net.parameters()): sw.data.copy_(n.data)
            for ep in range(epochs_ft):
                if ep % 2 == 1:
                    lam = np.random.beta(0.3,0.3); idx2 = torch.randperm(Xt.size(0), device=DEV)
                    Xb = lam*Xt + (1-lam)*Xt[idx2]; yb2 = lam*yt + (1-lam)*yt[idx2]
                else: Xb, yb2 = Xt, yt
                opt.zero_grad()
                pred = net(Xb)
                loss = F.smooth_l1_loss(pred, yb2)
                if use_rank: loss = loss + rank_w * rank_loss(pred, yb2)
                loss.backward(); opt.step(); sched.step()
                if use_swa and ep > epochs_ft*0.7: swa_update(swa_net, net, alpha=0.99)
            final_net = swa_net if use_swa else net
            final_net.eval()
            with torch.no_grad(): ps.append(final_net(torch.tensor(X_test, device=DEV)).cpu().numpy().ravel())
        p = expit(np.clip(np.mean(ps,0),-30,30))
        rho = float(spearmanr(Y_test, p)[0])
        th=np.quantile(Y_test,0.9); yb=(Y_test>=th).astype(int)
        try: auc=float(roc_auc_score(yb,p))
        except: auc=0.5
        results.append(eval_p(Y_test, p, "%s_%s" % (tag, ext_name)))

X_full_h, X_full_v, X_full_m = Xh_full, Xv_full, Xm_full

# ===== INNO fast screen (2 seeds, ~30s each on GPU) =====
print("===== INNO FAST SCREEN =====")
run_config("baseline", X_full_h, X_full_v, X_full_m)
run_config("SAM", X_full_h, X_full_v, X_full_m, use_sam=True)
run_config("rank_loss", X_full_h, X_full_v, X_full_m, use_rank=True)
run_config("SWA", X_full_h, X_full_v, X_full_m, use_swa=True)
run_config("SAM+rank+SWA", X_full_h, X_full_v, X_full_m, use_sam=True, use_rank=True, use_swa=True)

# ===== summary =====
print("\n===== INNO SCREEN RESULTS =====")
v_res = {r["tag"]: r["rho"] for r in results if "VRC" in r["tag"]}
m_res = {r["tag"]: r["rho"] for r in results if "MyImm" in r["tag"]}
for tag in v_res:
    print("%-28s VRC=%.4f MyImm=%.4f" % (tag, v_res[tag], m_res.get(tag,0)))
best_tag = max(v_res, key=lambda t: v_res[t] + m_res.get(t,0))
print("BEST:", best_tag, "VRC=%.4f MyImm=%.4f" % (v_res[best_tag], m_res.get(best_tag,0)))
json.dump(results, open(r"C:/EpiPrev/results/inno_screen.json","w"), ensure_ascii=False, indent=2)
print("WROTE inno_screen.json")