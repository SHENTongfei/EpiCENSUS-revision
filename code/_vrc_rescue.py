# -*- coding: utf-8 -*-
"""VRC RESCUE: 6 novel strategies to boost cross-domain transfer.
All GPU, fast screen (2-seed), INNO law applied."""
import os, json
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr, rankdata
from sklearn.metrics import roc_auc_score
import torch, torch.nn as nn
import torch.nn.functional as F
from torch.autograd import Function

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base"]
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)

def load_fusion(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

# ---- load data ----
Xh = load_fusion(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm_full_all = ld(r"C:/EpiPrev/data/myimm_embeddings/myimm/prot_t5_xl/embeddings.npz")  # only prot_t5 for 244k

Yh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)
Yv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)["Y"].astype(np.float32)

# bio features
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
Fh=bio_feat(seqs_h); Fv=bio_feat(seqs_v)

Xh_full=np.concatenate([Xh,Fh],1).astype(np.float32)
Xv_full=np.concatenate([Xv,Fv],1).astype(np.float32)
print("features: hfc=%s VRC=%s" % (Xh_full.shape, Xv_full.shape))

def to_logit(y):
    y=np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)

def to_rank(y):
    """Convert to percentile rank [0,1] - removes calibration issues entirely."""
    return (rankdata(y) / len(y)).astype(np.float32)

class GradReverse(Function):
    @staticmethod
    def forward(ctx, x, lamb):
        ctx.lamb = lamb
        return x.view_as(x)
    @staticmethod
    def backward(ctx, grad_output):
        return grad_output.neg() * ctx.lamb, None

def grad_reverse(x, lamb):
    return GradReverse.apply(x, lamb)

def build_net(d_in, h=256, drop=0.35, n_domain=1):
    backbone = nn.Sequential(
        nn.Linear(d_in,h), nn.ReLU(), nn.Dropout(drop),
        nn.Linear(h,128), nn.ReLU(), nn.Dropout(drop*0.5),
        nn.Linear(128,64), nn.ReLU()).to(DEV)
    head = nn.Linear(64,1).to(DEV)
    domain_cls = nn.Sequential(nn.Linear(64,32),nn.ReLU(),nn.Linear(32,n_domain)).to(DEV)
    return backbone, head, domain_cls

def eval_p(y, p, tag):
    rho=float(spearmanr(y,p)[0])
    th=np.quantile(y,0.9); yb=(y>=th).astype(int)
    try: auc=float(roc_auc_score(yb,p))
    except: auc=0.5
    print("  %-32s rho=%.4f AUROC=%.4f" % (tag,rho,auc))
    return {"tag":tag,"rho":rho,"AUROC":auc}

rng=np.random.RandomState(42)
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
results = []

def predict_dann(backbone, head, X):
    backbone.eval(); head.eval()
    with torch.no_grad():
        p = head(backbone(torch.tensor(X, device=DEV))).cpu().numpy().ravel()
    return expit(np.clip(p,-30,30))

def run_vrc(tag, train_fn, Xv_features, Yv_target):
    """Standard: pretrain hfc → FT 20% VRC → eval 80%."""
    nets = []
    for sd in range(2):
        net = train_fn(sd)
        nets.append(net)
    ps = []
    for net in nets:
        net.eval()
        Xt = torch.tensor(Xv_features[test_idx_v], device=DEV)
        with torch.no_grad(): ps.append(net(Xt).cpu().numpy().ravel())
    p = expit(np.clip(np.mean(ps,0),-30,30))
    return eval_p(Yv[test_idx_v], p, tag)

def standard_ft(net, X_ft, y_ft, epochs=80, lr=1e-4):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = torch.tensor(X_ft, device=DEV); yt = torch.tensor(y_ft, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        opt.zero_grad(); F.smooth_l1_loss(net(Xt), yt).backward(); opt.step(); sched.step()
    return net

# ===== S1 SKIPPED (DANN CUDA bug) =====
print("\n== S1 SKIPPED ==")

# ===== Strategy 2: Rank-target transform =====
print("\n== S2: Rank-target (eliminate calibration issue) ==")
Yh_rank = to_rank(Yh)
Yv_rank = to_rank(Yv)
y_h_rank = torch.tensor(Yh_rank, dtype=torch.float32, device=DEV).view(-1,1)

def train_rank_target(seed=0):
    torch.manual_seed(seed)
    backbone, head, _ = build_net(Xh_full.shape[1])
    opt = torch.optim.AdamW(list(backbone.parameters())+list(head.parameters()), lr=5e-4, weight_decay=1e-3)
    Xt = torch.tensor(Xh_full, device=DEV)
    for _ in range(200):
        opt.zero_grad(); F.smooth_l1_loss(head(backbone(Xt)), y_h_rank).backward(); opt.step()
    # FT on 20% VRC rank
    opt = torch.optim.AdamW(list(backbone.parameters())+list(head.parameters()), lr=1e-4)
    Xt_v = torch.tensor(Xv_full[ft_idx_v], device=DEV)
    yt_v_rank = torch.tensor(to_rank(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        opt.zero_grad(); F.smooth_l1_loss(head(backbone(Xt_v)), yt_v_rank).backward(); opt.step()
    return backbone, head

bb, hh = train_rank_target(seed=0)
p = predict_dann(bb, hh, Xv_full[test_idx_v])
r = eval_p(Yv[test_idx_v], p, "S2.RankTarget")
results.append(r)

# ===== Strategy 3: SKIP (dim mismatch) =====
print("\n== S3 SKIPPED (dim mismatch) ==")

# ===== Strategy 4: Progressive unfreezing =====
print("\n== S4: Progressive unfreezing ==")
def train_progressive(seed=0):
    torch.manual_seed(seed)
    backbone, head, _ = build_net(Xh_full.shape[1])
    opt = torch.optim.AdamW(list(backbone.parameters())+list(head.parameters()), lr=5e-4, weight_decay=1e-3)
    Xt = torch.tensor(Xh_full, device=DEV); yt = torch.tensor(to_logit(Yh), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(200):
        opt.zero_grad(); F.smooth_l1_loss(head(backbone(Xt)), yt).backward(); opt.step()
    # Stage 1: freeze backbone, only tune head on VRC
    for p in backbone.parameters(): p.requires_grad = False
    opt1 = torch.optim.AdamW(head.parameters(), lr=1e-3)
    Xt_v = torch.tensor(Xv_full[ft_idx_v], device=DEV)
    yt_v = torch.tensor(to_logit(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(40):
        opt1.zero_grad(); F.smooth_l1_loss(head(backbone(Xt_v)), yt_v).backward(); opt1.step()
    # Stage 2: unfreeze last backbone layer
    for p in backbone[-2:].parameters(): p.requires_grad = True
    opt2 = torch.optim.AdamW(list(backbone[-2:].parameters())+list(head.parameters()), lr=5e-5)
    for _ in range(30):
        opt2.zero_grad(); F.smooth_l1_loss(head(backbone(Xt_v)), yt_v).backward(); opt2.step()
    # Stage 3: unfreeze all
    for p in backbone.parameters(): p.requires_grad = True
    opt3 = torch.optim.AdamW(list(backbone.parameters())+list(head.parameters()), lr=2e-5)
    for _ in range(30):
        opt3.zero_grad(); F.smooth_l1_loss(head(backbone(Xt_v)), yt_v).backward(); opt3.step()
    return backbone, head

bb, hh = train_progressive(seed=0)
p = predict_dann(bb, hh, Xv_full[test_idx_v])
r = eval_p(Yv[test_idx_v], p, "S4.ProgressiveUnfreeze")
results.append(r)

# ===== Strategy 5: Mixed batches (hfc+VRC in FT) =====
print("\n== S5: Mixed batches FT ==")
def train_mixed_ft(seed=0):
    torch.manual_seed(seed)
    backbone, head, _ = build_net(Xh_full.shape[1])
    opt = torch.optim.AdamW(list(backbone.parameters())+list(head.parameters()), lr=5e-4, weight_decay=1e-3)
    Xt = torch.tensor(Xh_full, device=DEV); yt = torch.tensor(to_logit(Yh), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(200):
        opt.zero_grad(); F.smooth_l1_loss(head(backbone(Xt)), yt).backward(); opt.step()
    # FT with mixed hfc+VRC batches
    Xt_v = torch.tensor(Xv_full[ft_idx_v], device=DEV)
    yt_v = torch.tensor(to_logit(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    opt = torch.optim.AdamW(list(backbone.parameters())+list(head.parameters()), lr=1e-4)
    n_hfc_ft = min(len(Xt_v), 2000)
    hfc_sample = torch.tensor(Xh_full[rng.choice(len(Xh_full), n_hfc_ft, replace=False)], device=DEV)
    yfc_sample = torch.tensor(to_logit(Yh[rng.choice(len(Yh), n_hfc_ft, replace=False)]), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        # mixed batch: 50% VRC + 50% hfc
        X_batch = torch.cat([Xt_v, hfc_sample], 0)
        y_batch = torch.cat([yt_v, yfc_sample], 0)
        opt.zero_grad(); F.smooth_l1_loss(head(backbone(X_batch)), y_batch).backward(); opt.step()
    return backbone, head

bb, hh = train_mixed_ft(seed=0)
p = predict_dann(bb, hh, Xv_full[test_idx_v])
r = eval_p(Yv[test_idx_v], p, "S5.MixedBatchesFT")
results.append(r)

# ===== Strategy 6: Binary classification (recognized vs not) =====
print("\n== S6: Binary classification ==")
# VRC: Y > 0.01 = recognized epitope (any reactivity)
Yv_binary = (Yv > 0.01).astype(np.float32)
print("  VRC binary positive rate=%.3f" % Yv_binary.mean())

def train_binary(seed=0):
    torch.manual_seed(seed)
    backbone, head, _ = build_net(Xh_full.shape[1])
    # pretrain regression on hfc
    opt = torch.optim.AdamW(list(backbone.parameters())+list(head.parameters()), lr=5e-4, weight_decay=1e-3)
    Xt = torch.tensor(Xh_full, device=DEV); yt = torch.tensor(to_logit(Yh), dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(200):
        opt.zero_grad(); F.smooth_l1_loss(head(backbone(Xt)), yt).backward(); opt.step()
    # FT binary classification on 20% VRC
    binary_head = nn.Linear(64,1).to(DEV)
    opt2 = torch.optim.AdamW(list(backbone.parameters())+list(binary_head.parameters()), lr=1e-4)
    Xt_v = torch.tensor(Xv_full[ft_idx_v], device=DEV)
    yt_v_bin = torch.tensor(Yv_binary[ft_idx_v], dtype=torch.float32, device=DEV).view(-1,1)
    for _ in range(80):
        opt2.zero_grad()
        pred = binary_head(backbone(Xt_v))
        F.binary_cross_entropy_with_logits(pred, yt_v_bin).backward()
        opt2.step()
    binary_head.eval(); backbone.eval()
    with torch.no_grad():
        p = torch.sigmoid(binary_head(backbone(torch.tensor(Xv_full[test_idx_v], device=DEV)))).cpu().numpy().ravel()
    return p

p_bin = train_binary(seed=0)
# evaluate binary AUROC (recognized vs not)
auc_bin = float(roc_auc_score((Yv[test_idx_v]>0.01).astype(int), p_bin))
rho_bin = float(spearmanr(Yv[test_idx_v], p_bin)[0])
print("  S6.Binary: AUROC=%.4f rho=%.4f" % (auc_bin, rho_bin))
results.append({"tag":"S6.Binary","rho":rho_bin,"AUROC":auc_bin})

# ===== summary =====
print("\n===== VRC RESCUE RESULTS =====")
for r in results:
    print("  %-32s rho=%.4f AUROC=%.4f" % (r["tag"], r["rho"], r.get("AUROC",0)))
best = max(results, key=lambda x: x["rho"])
print("BEST:", best["tag"], "rho=%.4f" % best["rho"])
json.dump(results, open(r"C:/EpiPrev/results/vrc_rescue.json","w"), ensure_ascii=False, indent=2)
print("WROTE vrc_rescue.json")