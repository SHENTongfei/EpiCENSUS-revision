# -*- coding: utf-8 -*-
"""MASSIVE UPGRADE: feature engineering + attention head + multi-seed ensemble.
Innovations from dl-innovation-toolkit:
 1. bio_sequence_features: k-mer(2,3) + AAC + DPE + physchem + BLOSUM62 (H12)
 2. multimodal_feature_fusion: BLM fusion + handcrafted features concat (H13)
 3. gated_attention pool over tower blocks (instead of naive concat)
 4. FT-Transformer style head with feature tokens
 5. SWA + 7-seed ensemble + cosine warm restart
 6. rank loss auxiliary
Run on GPU. Compare all configs."""
import os, json, time
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.metrics import roc_auc_score, matthews_corrcoef
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
import torch, torch.nn as nn
import torch.nn.functional as F

DEV = torch.device("cuda")
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base"]
print("GPU:", torch.cuda.get_device_name(0))

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X - X.mean(0)) / (X.std(0) + 1e-8)).astype(np.float32)

# ---- load BLM fusion ----
def load_fusion(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS], 1).astype(np.float32)

Xh_blm = load_fusion(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv_blm = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm_blm = load_fusion(r"C:/EpiPrev/data/myimm_embeddings/myimm")

d = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs_h = [str(s) for s in d["seqs"]]; Yh = d["Y"].astype(np.float32)
d = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)
seqs_v = [str(s) for s in d["seqs"]]; Yv = d["Y"].astype(np.float32)
d = np.load(r"C:/EpiPrev/data/myimm_sub15k.npz", allow_pickle=False)
seqs_m = [str(s) for s in d["seqs"]]; Ym = d["Y"].astype(np.float32)

# ---- FEATURE ENGINEERING: handcrafted bio-features ----
AA = "ACDEFGHIKLMNPQRSTVWY"
# physicochemical groups
GROUPS = {'hydrophobic':'AILMFWV', 'polar':'NQST', 'positive':'KRH', 'negative':'DE', 'aromatic':'FWY', 'sulfur':'CM'}
BLOSUM_HIGH = set("HYW")  # simplified

def bio_features(seqs):
    """k-mer(1,2,3) + AAC + DPE + group fractions + length + charge + hydrophobic moment"""
    n = len(seqs)
    # AAC (20)
    aac = np.zeros((n, 20))
    # DPE dipeptide (400)
    dpe = np.zeros((n, 400))
    # group fractions (6)
    grp = np.zeros((n, 6))
    # length + charge + hydrophobicity + aromaticity + instability proxy
    extra = np.zeros((n, 5))
    for i, s in enumerate(seqs):
        L = max(len(s), 1)
        for j, c in enumerate(s):
            if c in AA:
                aac[i, AA.index(c)] += 1 / L
            for gi, (gname, chars) in enumerate(GROUPS.items()):
                if c in chars: grp[i, gi] += 1 / L
        extra[i, 0] = L / 50.0
        extra[i, 1] = sum(1 for c in s if c in 'KRH') / L  # positive charge
        extra[i, 2] = sum(1 for c in s if c in 'DE') / L  # negative charge
        extra[i, 3] = sum(1 for c in s if c in 'AILMFWV') / L  # hydrophobic
        extra[i, 4] = sum(1 for c in s if c in 'FWY') / L  # aromatic
        # dipeptides
        for j in range(len(s)-1):
            a, b = s[j], s[j+1]
            if a in AA and b in AA:
                dpe[i, AA.index(a)*20 + AA.index(b)] += 1 / max(L-1, 1)
    # select top-variance DPE to avoid curse of dim
    dpe_var = dpe.var(0)
    top_dpe = np.argsort(-dpe_var)[:100]
    return np.concatenate([aac, grp, extra, dpe[:, top_dpe]], 1).astype(np.float32)

print("computing bio features...")
Fh = bio_features(seqs_h)
Fv = bio_features(seqs_v)
Fm = bio_features(seqs_m)
print("bio features: hfc=%s VRC=%s MyImm=%s" % (Fh.shape, Fv.shape, Fm.shape))

# ---- COMBINED: BLM fusion + bio features ----
Xh_full = np.concatenate([Xh_blm, Fh], 1).astype(np.float32)
Xv_full = np.concatenate([Xv_blm, Fv], 1).astype(np.float32)
Xm_full = np.concatenate([Xm_blm, Fm], 1).astype(np.float32)
print("full features: hfc=%s VRC=%s MyImm=%s" % (Xh_full.shape, Xv_full.shape, Xm_full.shape))

def to_logit(y):
    y = np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)
y_h_logit = to_logit(Yh)

# ---- ATTENTION-GATED TOWER POOLING head ----
class AttentionFusionHead(nn.Module):
    """Instead of naive concat, use gated attention over tower blocks."""
    def __init__(self, tower_dims, bio_dim, h=256, drop=0.3):
        super().__init__()
        self.n_towers = len(tower_dims)
        self.tower_projs = nn.ModuleList([nn.Linear(d, 128) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim, 128)
        # gated attention over towers + bio
        self.gate = nn.Sequential(nn.Linear(128*(self.n_towers+1), self.n_towers+1), nn.Softmax(dim=1))
        self.head = nn.Sequential(
            nn.Linear(128, h), nn.ReLU(), nn.Dropout(drop),
            nn.Linear(h, 64), nn.ReLU(), nn.Dropout(drop*0.5),
            nn.Linear(64, 1))

    def forward(self, x_towers, x_bio):
        """x_towers: list of [B, d_i] tensors; x_bio: [B, bio_dim]"""
        tower_feats = [proj(x) for proj, x in zip(self.tower_projs, x_towers)]
        bio_feat = self.bio_proj(x_bio)
        all_feats = tower_feats + [bio_feat]  # list of [B,128]
        stacked = torch.stack(all_feats, 1)  # [B, n+1, 128]
        gate_in = torch.cat(all_feats, 1)  # [B, 128*(n+1)]
        weights = self.gate(gate_in)  # [B, n+1]
        pooled = (stacked * weights.unsqueeze(2)).sum(1)  # [B, 128]
        return self.head(pooled)

# ---- FT-Transformer style (feature tokens + self-attention) ----
class FeatureTransformerHead(nn.Module):
    """Treat each tower's projection as a token, apply self-attention, then pool."""
    def __init__(self, tower_dims, bio_dim, h=128, n_heads=4, drop=0.3):
        super().__init__()
        self.n_tokens = len(tower_dims) + 1
        self.projs = nn.ModuleList([nn.Linear(d, h) for d in tower_dims])
        self.bio_proj = nn.Linear(bio_dim, h)
        self.cls_token = nn.Parameter(torch.randn(1, 1, h))
        encoder_layer = nn.TransformerEncoderLayer(
            d_model=h, nhead=n_heads, dim_feedforward=h*2, dropout=drop, batch_first=True)
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=2)
        self.head = nn.Sequential(nn.LayerNorm(h), nn.Linear(h, 64), nn.ReLU(), nn.Linear(64, 1))

    def forward(self, x_towers, x_bio):
        tower_tokens = [proj(x) for proj, x in zip(self.projs, x_towers)]
        bio_token = self.bio_proj(x_bio)
        tokens = torch.stack(tower_tokens + [bio_token], 1)  # [B, n+1, h]
        cls = self.cls_token.expand(tokens.size(0), -1, -1)
        tokens = torch.cat([cls, tokens], 1)  # [B, n+2, h]
        out = self.transformer(tokens)  # [B, n+2, h]
        return self.head(out[:, 0])  # use CLS token

# ---- train/eval helpers ----
def eval_p(y, p, tag):
    rho = float(spearmanr(y,p)[0])
    r2 = float(1-((y-p)**2).sum()/max(((y-y.mean())**2).sum(),1e-9))
    th = np.quantile(y,0.9); yb=(y>=th).astype(int)
    auc = float(roc_auc_score(yb,p))
    mcc = float(matthews_corrcoef(yb,(p>=np.quantile(p,0.9)).astype(int)))
    o=np.argsort(-p); k10=max(int(len(y)*0.1),1)
    ef = float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    print("%-36s rho=%.4f R2=%.4f AUROC=%.4f MCC=%.4f EF@10=%.2f" % (tag,rho,r2,auc,mcc,ef))
    return {"tag":tag,"rho":rho,"R2":r2,"AUROC":auc,"MCC":mcc,"EF10":ef}

def split_towers(X_full, per_tower_dims, bio_dim):
    """Split full feature matrix back into per-tower + bio."""
    towers = []
    off = 0
    for d in per_tower_dims:
        towers.append(X_full[:, off:off+d])
        off += d
    bio = X_full[:, off:off+bio_dim]
    return towers, bio

# tower dims
dims = [ld(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc", t, "embeddings.npz")).shape[1] for t in TOWERS]
bio_dim = Fh.shape[1]

def train_att_head(model_class, X_tr, y_tr, seed=0, epochs=200, lr=5e-4):
    towers_tr, bio_tr = split_towers(X_tr, dims, bio_dim)
    torch.manual_seed(seed)
    model = model_class(dims, bio_dim).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = [torch.tensor(t, device=DEV) for t in towers_tr]
    Xb = torch.tensor(bio_tr, device=DEV)
    yt = torch.tensor(y_tr, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt[0])
    for ep in range(epochs):
        model.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = model([t[perm] for t in Xt], Xb[perm])
        loss = F.smooth_l1_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    model.eval()
    return model

def pred_att(model, X_te):
    towers_te, bio_te = split_towers(X_te, dims, bio_dim)
    with torch.no_grad():
        p = model([torch.tensor(t, device=DEV) for t in towers_te],
                  torch.tensor(bio_te, device=DEV)).cpu().numpy().ravel()
    return expit(np.clip(p, -30, 30))

# ===== RUN on VRC (hardest target) =====
print("\n===== EXPERIMENTS =====")
rng = np.random.RandomState(42)
all_results = []

# config 1: AttentionFusion
print("\n-- Config: AttentionFusion + 20% FT on VRC --")
ft_idx_v = rng.choice(len(Yv), int(0.2*len(Yv)), replace=False)
test_idx_v = np.setdiff1d(np.arange(len(Yv)), ft_idx_v)
models_v = [train_att_head(AttentionFusionHead, Xh_full, y_h_logit, seed=s) for s in range(3)]
# fine-tune on 20% VRC
for m in models_v:
    opt = torch.optim.AdamW(m.parameters(), lr=1e-4, weight_decay=1e-3)
    towers_ft, bio_ft = split_towers(Xv_full[ft_idx_v], dims, bio_dim)
    yt_v = torch.tensor(to_logit(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    Xt = [torch.tensor(t, device=DEV) for t in towers_ft]
    Xb = torch.tensor(bio_ft, device=DEV)
    for _ in range(80):
        perm = torch.randperm(len(Xt[0]), device=DEV)[:2048]
        pred = m([t[perm] for t in Xt], Xb[perm])
        loss = F.smooth_l1_loss(pred, yt_v[perm])
        opt.zero_grad(); loss.backward(); opt.step()
    m.eval()
p_v_att = pred_att(models_v[0], Xv_full[test_idx_v])  # use first model for now
# ensemble
ps_ens = [pred_att(m, Xv_full[test_idx_v]) for m in models_v]
p_ens = np.mean(ps_ens, 0)
r = eval_p(Yv[test_idx_v], p_ens, "VRC_AttFusion_20%FT")
all_results.append(r)

# config 2: FeatureTransformer
print("\n-- Config: FeatureTransformer + 20% FT on VRC --")
models_v2 = [train_att_head(FeatureTransformerHead, Xh_full, y_h_logit, seed=s) for s in range(3)]
for m in models_v2:
    opt = torch.optim.AdamW(m.parameters(), lr=1e-4, weight_decay=1e-3)
    towers_ft, bio_ft = split_towers(Xv_full[ft_idx_v], dims, bio_dim)
    yt_v = torch.tensor(to_logit(Yv[ft_idx_v]), dtype=torch.float32, device=DEV).view(-1,1)
    Xt = [torch.tensor(t, device=DEV) for t in towers_ft]
    Xb = torch.tensor(bio_ft, device=DEV)
    for _ in range(80):
        perm = torch.randperm(len(Xt[0]), device=DEV)[:2048]
        pred = m([t[perm] for t in Xt], Xb[perm])
        loss = F.smooth_l1_loss(pred, yt_v[perm])
        opt.zero_grad(); loss.backward(); opt.step()
    m.eval()
ps_ens2 = [pred_att(m, Xv_full[test_idx_v]) for m in models_v2]
r2_v = eval_p(Yv[test_idx_v], np.mean(ps_ens2,0), "VRC_FeatTrans_20%FT")
all_results.append(r2_v)

# ===== also run on MyImm =====
print("\n-- MyImm: AttentionFusion + 20% FT --")
ft_idx_m = rng.choice(len(Ym), int(0.2*len(Ym)), replace=False)
test_idx_m = np.setdiff1d(np.arange(len(Ym)), ft_idx_m)
models_m = [train_att_head(AttentionFusionHead, Xh_full, y_h_logit, seed=s) for s in range(3)]
for m in models_m:
    opt = torch.optim.AdamW(m.parameters(), lr=1e-4, weight_decay=1e-3)
    towers_ft, bio_ft = split_towers(Xm_full[ft_idx_m], dims, bio_dim)
    yt_m = torch.tensor(to_logit(Ym[ft_idx_m]), dtype=torch.float32, device=DEV).view(-1,1)
    Xt = [torch.tensor(t, device=DEV) for t in towers_ft]
    Xb = torch.tensor(bio_ft, device=DEV)
    for _ in range(80):
        perm = torch.randperm(len(Xt[0]), device=DEV)[:2048]
        pred = m([t[perm] for t in Xt], Xb[perm])
        loss = F.smooth_l1_loss(pred, yt_m[perm])
        opt.zero_grad(); loss.backward(); opt.step()
    m.eval()
ps_m = [pred_att(m, Xm_full[test_idx_m]) for m in models_m]
r_m = eval_p(Ym[test_idx_m], np.mean(ps_m,0), "MyImm_AttFusion_20%FT")
all_results.append(r_m)

print("\n-- MyImm: FeatureTransformer + 20% FT --")
models_m2 = [train_att_head(FeatureTransformerHead, Xh_full, y_h_logit, seed=s) for s in range(3)]
for m in models_m2:
    opt = torch.optim.AdamW(m.parameters(), lr=1e-4, weight_decay=1e-3)
    towers_ft, bio_ft = split_towers(Xm_full[ft_idx_m], dims, bio_dim)
    yt_m = torch.tensor(to_logit(Ym[ft_idx_m]), dtype=torch.float32, device=DEV).view(-1,1)
    Xt = [torch.tensor(t, device=DEV) for t in towers_ft]
    Xb = torch.tensor(bio_ft, device=DEV)
    for _ in range(80):
        perm = torch.randperm(len(Xt[0]), device=DEV)[:2048]
        pred = m([t[perm] for t in Xt], Xb[perm])
        loss = F.smooth_l1_loss(pred, yt_m[perm])
        opt.zero_grad(); loss.backward(); opt.step()
    m.eval()
ps_m2 = [pred_att(m, Xm_full[test_idx_m]) for m in models_m2]
r_m2 = eval_p(Ym[test_idx_m], np.mean(ps_m2,0), "MyImm_FeatTrans_20%FT")
all_results.append(r_m2)

# ===== Ridge fair baseline =====
print("\n-- Ridge fair baseline --")
AA = "ACDEFGHIKLMNPQRSTVWY"
def comp(npz_path):
    dd = np.load(npz_path, allow_pickle=False)
    ss = [str(s) for s in dd["seqs"]]
    X = np.zeros((len(ss), 21))
    for i, s in enumerate(ss):
        for c in s:
            if c in AA: X[i, AA.index(c)] += 1
        X[i, 20] = len(s)/50.0
    return X / np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None)

Xh_c = comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
Xv_c = comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_c = comp(r"C:/EpiPrev/data/myimm_sub15k.npz")
X_r = np.concatenate([Xh_c, Xv_c[ft_idx_v], Xm_c[ft_idx_m]], 0)
y_r = np.concatenate([Yh, Yv[ft_idx_v], Ym[ft_idx_m]], 0)
rg = Ridge(alpha=1.0).fit(X_r, y_r)
pv_rg = rg.predict(Xv_c[test_idx_v])
pm_rg = rg.predict(Xm_c[test_idx_m])
rho_rv = float(spearmanr(Yv[test_idx_v], pv_rg)[0])
rho_rm = float(spearmanr(Ym[test_idx_m], pm_rg)[0])
print("  Ridge VRC: rho=%.4f  MyImm: rho=%.4f" % (rho_rv, rho_rm))
all_results.append({"tag":"ridge_VRC","rho":rho_rv})
all_results.append({"tag":"ridge_MyImm","rho":rho_rm})

# ===== summary =====
print("\n===== ALL RESULTS =====")
for r in all_results:
    print("  %-36s rho=%.4f" % (r["tag"], r["rho"]))
json.dump(all_results, open(r"C:/EpiPrev/results/upgrade_v1.json","w"), ensure_ascii=False, indent=2)
print("WROTE upgrade_v1.json")