# -*- coding: utf-8 -*-
"""TRUE in-silico mutagenesis with real re-embedding (esm2_650M channel):
1. train P3-style model on esm2_650M+bio (hfc 80%), evaluate on held 20%
2. take top-10 predicted held-out peptides, generate ALL single mutants
3. re-embed mutants with esm2_650M (HF, mean-pool, z-scored w/ reference stats)
4. model delta per (position, AA) -> sequence-level preference of the MODEL
Outputs: results/interp/G_true_ism_650M.json"""
import os, json, time, warnings
import numpy as np
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
t0 = time.time()
OUT = r"C:/EpiPrev/results/interp"
AA = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}
TOWER = "esm2_650M"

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

dh = np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz", allow_pickle=False)
seqs = [str(s) for s in dh["seqs"]]; Y = dh["Y"].astype(np.float32)
B = (Y >= np.quantile(Y, 0.80)).astype(np.float32)
dv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)
seqs_v = [str(s) for s in dv["seqs"]]
Fh = bio_feat(seqs); Fv = bio_feat(seqs_v)
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)

emb_all = np.asarray(np.load(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc", TOWER, "embeddings.npz"), allow_pickle=False)["arr"], dtype=np.float32)
mu, sd = emb_all.mean(0), emb_all.std(0)+1e-8
X = np.concatenate([(emb_all-mu)/sd, Fh[:, kb]], 1).astype(np.float32)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
def make_opt(net, lr, epochs):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    return opt, sched
def train_full(net, X_, y, epochs=250, lr=5e-4, bs=4096):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X_, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        loss = F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
def shrink_perturb(net, lam=0.7, sigma=0.05):
    with torch.no_grad():
        for p in net.parameters():
            p.mul_(lam).add_(torch.randn_like(p)*sigma)
def train_ft(net, X_, y, epochs=100, lr=1e-4):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X_, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); opt.zero_grad()
        loss = F.binary_cross_entropy_with_logits(net(Xt), yt)
        loss.backward(); opt.step(); sched.step()
    net.eval()
def predict(net, X_):
    net.eval()
    with torch.no_grad():
        return torch.sigmoid(net(torch.tensor(X_, device=DEV))).cpu().numpy().ravel()

from sklearn.model_selection import GroupKFold
gkf2 = GroupKFold(5)
tr, te = next(gkf2.split(np.zeros(len(Y)), B, groups=seg_id))
torch.manual_seed(0)
net = build_net(X.shape[1])
train_full(net, X[tr], B[tr])
shrink_perturb(net, 0.7, 0.05)
train_ft(net, X[tr], B[tr])
p_te = predict(net, X[te])
from sklearn.metrics import roc_auc_score
auc = float(roc_auc_score(B[te].astype(int), p_te))
print("650M-channel held-out AUROC=%.4f" % auc, flush=True)

top_local = np.argsort(-p_te)[:10]
top_seqs = [seqs[te[i]] for i in top_local]
print("top-10 peptides:", top_seqs[:3], "...", flush=True)

# ---- re-embed mutants with esm2_650M (HF) ----
from transformers import EsmModel, EsmTokenizer
tok = EsmTokenizer.from_pretrained(r"C:/PLM/models/esm2_650M")
mdl = EsmModel.from_pretrained(r"C:/PEM_PLACEHOLDER" if False else r"C:/PLM/models/esm2_650M")
mdl.eval().to(DEV)

def embed_batch(seq_list, bs=256):
    reps = []
    for s0 in range(0, len(seq_list), bs):
        chunk = [s.upper() for s in seq_list[s0:s0+bs]]
        enc = tok(chunk, return_tensors="pt", padding=True).to(DEV)
        with torch.no_grad():
            out = mdl(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]).last_hidden_state
        mask = enc["attention_mask"].unsqueeze(-1).float()
        pooled = (out*mask).sum(1)/mask.sum(1)
        reps.append(pooled.cpu().numpy())
    return np.concatenate(reps, 0)

mut_seqs, owner, posn, newaa = [], [], [], []
for pi, s in enumerate(top_seqs):
    for j in range(len(s)):
        for c2 in AA:
            if c2 == s[j]: continue
            mut_seqs.append(s[:j]+c2+s[j+1:]); owner.append(pi); posn.append(j); newaa.append(c2)
print("mutants: %d" % len(mut_seqs), flush=True)
E = embed_batch(mut_seqs)
Ez = (E - mu)/sd
Fm_ = bio_feat(mut_seqs)
Xm = np.concatenate([Ez, Fm_[:, kb]], 1).astype(np.float32)
p_mut = predict(net, Xm)

owner = np.array(owner); posn = np.array(posn); newaa = np.array(newaa)
p0 = p_te[top_local]
delta = p_mut - p0[owner]
# fav(aa) = -mean(delta | newaa) : replacing TO aa raises pred => aa unfavorable in that context
fav_to = {a: float(delta[newaa == a].mean()) for a in AA}
# favorable-for-prevalence score per ORIGINAL aa: removing original aa (any substitution) drops pred
fav_orig = {a: [] for a in AA}
for pi, s in enumerate(top_seqs):
    m = owner == pi
    for j, c1 in enumerate(s):
        d = delta[m & (posn == j)]
        if len(d): fav_orig[c1].append(-d.mean())
fav_orig = {a: float(np.mean(v)) if v else None for a, v in fav_orig.items()}

out = {"heldout_auroc_650M_channel": auc, "n_mutants": len(mut_seqs),
       "substituting_TO_aa_mean_delta_pred (positive=aa disfavored by model)": dict(sorted(fav_to.items(), key=lambda kv: -kv[1])),
       "removing_ORIG_aa_lowers_pred (positive=aa favorable for prevalence)": {k: v for k, v in sorted(fav_orig.items(), key=lambda kv: -(kv[1] or 0))}}
json.dump(out, open(OUT+"/G_true_ism_650M.json", "w"), indent=1)
print(json.dumps(out, indent=1)[:1500])
print("DONE (%.1f min)" % ((time.time()-t0)/60))
