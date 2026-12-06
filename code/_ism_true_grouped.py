# -*- coding: utf-8 -*-
"""M5 re-validation: TRUE ISM (esm2_650M channel) with SEGMENT-GROUPED-trained
model (never saw the scan variants' segments in training). Same 650M+bio features."""
import os, csv, json, time, warnings
import numpy as np
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
t0 = time.time()
OUT = r"C:/EpiPrev/results/interp"
AA = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}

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
seqs = [str(s) for s in dh["seqs"]]
Y = dh["Y"].astype(np.float32)
B = (Y >= np.quantile(Y, 0.80)).astype(np.float32)
prefix = np.load(r"C:/EpiPrev/data/hfc_segments.npy", allow_pickle=True)
seg_ix = {s: i for i, s in enumerate(sorted(set(prefix.tolist())))}
seg_id = np.array([seg_ix[p] for p in prefix.tolist()])
dv = np.load(r"C:/EpiPrev/data/vrc2_immunoprev.npz", allow_pickle=True)
seqs_v = [str(s) for s in dv["seqs"]]
Fh = bio_feat(seqs); Fv = bio_feat(seqs_v)
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)
emb = np.asarray(np.load(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc", "esm2_650M", "embeddings.npz"), allow_pickle=False)["arr"], dtype=np.float32)
mu, sd = emb.mean(0), emb.std(0)+1e-8
X = np.concatenate([(emb-mu)/sd, Fh[:, kb]], 1).astype(np.float32)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
def train_full(net, X_, y, epochs=250, lr=5e-4, bs=4096):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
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
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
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
from sklearn.metrics import roc_auc_score
gkf = GroupKFold(5)
tr, te = next(gkf.split(X, B, groups=seg_id))
torch.manual_seed(0)
net = build_net(X.shape[1])
train_full(net, X[tr], B[tr])
shrink_perturb(net, 0.7, 0.05)
train_ft(net, X[tr], B[tr])
p_te = predict(net, X[te])
print("grouped 650M-channel held-out AUROC=%.4f" % roc_auc_score(B[te].astype(int), p_te), flush=True)

top_local = np.argsort(-p_te)[:10]
top_seqs = [seqs[te[i]] for i in top_local]

from transformers import EsmModel, EsmTokenizer
tok = EsmTokenizer.from_pretrained(r"C:/PLM/models/esm2_650M")
mdl = EsmModel.from_pretrained(r"C:/PLM/models/esm2_650M"); mdl.eval().to(DEV)

def embed_batch(seq_list, bs=256):
    reps = []
    for s0 in range(0, len(seq_list), bs):
        chunk = [s.upper() for s in seq_list[s0:s0+bs]]
        enc = tok(chunk, return_tensors="pt", padding=True).to(DEV)
        with torch.no_grad():
            out = mdl(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]).last_hidden_state
        mask = enc["attention_mask"].unsqueeze(-1).float()
        reps.append(((out*mask).sum(1)/mask.sum(1)).cpu().numpy())
    return np.concatenate(reps, 0)

mut_seqs = []
for s in top_seqs:
    for j in range(len(s)):
        for c2 in AA:
            if c2 != s[j]:
                mut_seqs.append(s[:j]+c2+s[j+1:])
print("mutants: %d" % len(mut_seqs), flush=True)
E = embed_batch(mut_seqs)
Ez = (E - mu)/sd
Xm = np.concatenate([Ez, bio_feat(mut_seqs)[:, kb]], 1).astype(np.float32)
p_mut = predict(net, Xm)

p0 = p_te[top_local]
k = 0
delta_sum = np.zeros((56, 20)); delta_cnt = np.zeros(56)
for si, s in enumerate(top_seqs):
    for j in range(len(s)):
        for c2 in AA:
            if c2 == s[j]: continue
            delta_sum[j, AA.index(c2)] += p_mut[k] - p0[si]; k += 1
        delta_cnt[j] += 1
prof = delta_sum / np.clip(delta_cnt[:, None], 1, None)
fav_orig = {AA[kk]: float(-prof[:, kk].mean()) for kk in range(20)}
fav_orig = dict(sorted(fav_orig.items(), key=lambda kv: -kv[1]))
out = {"heldout_auroc_grouped_650M": float(roc_auc_score(B[te].astype(int), p_te)),
       "n_mutants": len(mut_seqs),
       "removing_ORIG_aa_lowers_pred_grouped": fav_orig}
json.dump(out, open(OUT + "/G_true_ism_650M_grouped.json", "w"), indent=1)
print(json.dumps(fav_orig, indent=1))
print("DONE (%.1f min)" % ((time.time()-t0)/60))
