# -*- coding: utf-8 -*-
"""C-redo: hfc surrogate distillation on FULL 46k with 5-fold OOF model preds
(no leakage), then ISM on top-60 predicted hfc peptides -> model-learned AA
preferences. Same 27 invariant bio dims as the main pipeline (hfc-vs-VRC shift)."""
import os, json, time, warnings
import numpy as np
import torch, torch.nn as nn
import torch.nn.functional as F
warnings.filterwarnings("ignore")

DEV = torch.device("cuda")
t0 = time.time()
OUT = r"C:/EpiPrev/results/interp"
TOWERS = ["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base","esm2_3B"]
AA = "ACDEFGHIKLMNPQRSTVWY"
GROUPS = {'hydro':'AILMFWV','polar':'NQST','pos':'KRH','neg':'DE','arom':'FWY'}

def ld(p): return np.asarray(np.load(p, allow_pickle=False)["arr"], dtype=np.float32)
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)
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
seqs_h = [str(s) for s in dh["seqs"]]; Yh = dh["Y"].astype(np.float32)
Bh = (Yh >= np.quantile(Yh, 0.80)).astype(np.float32)
dv = np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz", allow_pickle=False)
seqs_v = [str(s) for s in dv["seqs"]]
Fh = bio_feat(seqs_h); Fv = bio_feat(seqs_v)
shift = np.abs(Fh.mean(0)-Fv.mean(0))/(Fh.std(0)+Fv.std(0)+1e-8)
kb = shift <= np.quantile(shift, 0.90)
Xh = np.concatenate([np.concatenate([zsc(ld(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc", t, "embeddings.npz"))) for t in TOWERS], 1), Fh[:, kb]], 1).astype(np.float32)

def build_net(d_in, h=256, drop=0.35):
    return nn.Sequential(nn.Linear(d_in,h),nn.ReLU(),nn.Dropout(drop),
                         nn.Linear(h,128),nn.ReLU(),nn.Dropout(drop*0.5),
                         nn.Linear(128,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
def make_opt(net, lr, epochs):
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    return opt, sched
def train_full(net, X, y, epochs=250, lr=5e-4, bs=4096):
    opt, sched = make_opt(net, lr, epochs)
    Xt = torch.tensor(X, device=DEV); yt = torch.tensor(y, dtype=torch.float32, device=DEV).view(-1,1)
    for ep in range(epochs):
        net.train(); perm = torch.randperm(len(Xt), device=DEV)[:bs]
        loss = F.binary_cross_entropy_with_logits(net(Xt[perm]), yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    net.eval()
def predict(net, X):
    net.eval()
    with torch.no_grad():
        out = []
        for s in range(0, len(X), 8192):
            out.append(torch.sigmoid(net(torch.tensor(X[s:s+8192], device=DEV))).cpu().numpy().ravel())
        return np.concatenate(out)

from sklearn.model_selection import KFold
from sklearn.metrics import roc_auc_score
kf = KFold(5, shuffle=True, random_state=0)
oof = np.zeros(len(Yh), dtype=np.float32)
for tr, te in kf.split(Yh):
    torch.manual_seed(0)
    net = build_net(Xh.shape[1])
    train_full(net, Xh[tr], Bh[tr])
    oof[te] = predict(net, Xh[te])
print("OOF AUROC=%.4f" % roc_auc_score(Bh.astype(int), oof), flush=True)
np.save(os.path.join(OUT, "hfc_oof_preds.npy"), oof)

def onehot(seqs_, L=56):
    X = np.zeros((len(seqs_), L*25), dtype=np.float32)
    for i,s in enumerate(seqs_):
        for j,c in enumerate(s[:L]):
            if c in AA: X[i, j*25+AA.index(c)] = 1.0
    return X

class SurCNN(nn.Module):
    def __init__(self):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv1d(25, 96, 5, padding=2), nn.ReLU(), nn.Conv1d(96, 96, 5, padding=2), nn.ReLU(),
            nn.Conv1d(96, 64, 3, padding=1), nn.ReLU(),
            nn.AdaptiveAvgPool1d(8), nn.Flatten(), nn.Linear(64*8, 64), nn.ReLU(), nn.Linear(64,1)).to(DEV)
    def forward(self, x):
        return self.net(x.view(x.size(0), 25, -1))

X_seq = onehot(seqs_h)
torch.manual_seed(0)
sur = SurCNN()
opt, sched = make_opt(sur, 1e-3, 150)
Xt = torch.tensor(X_seq, device=DEV)
yt = torch.tensor(np.clip(oof, 0, 1), dtype=torch.float32, device=DEV).view(-1, 1)
n = len(Xt)
for ep in range(150):
    sur.train(); perm = torch.randperm(n, device=DEV)[:8192]
    loss = F.mse_loss(torch.sigmoid(sur(Xt[perm])), yt[perm])
    opt.zero_grad(); loss.backward(); opt.step(); sched.step()
sur.eval()
with torch.no_grad():
    p_sur = torch.sigmoid(sur(Xt)).cpu().numpy().ravel()
r_all = float(np.corrcoef(oof, p_sur)[0, 1])
print("hfc surrogate r(all 46k)=%.4f" % r_all, flush=True)

def ism_scan(idx_list, sign):
    delta_sum = np.zeros((56, 20)); delta_cnt = np.zeros(56)
    for i in idx_list:
        s = seqs_h[i]
        with torch.no_grad(): p0 = float(torch.sigmoid(sur(torch.tensor(X_seq[i:i+1], device=DEV))))
        for j in range(len(s)):
            for c2 in AA:
                if c2 == s[j]: continue
                s2 = s[:j]+c2+s[j+1:]
                with torch.no_grad():
                    p2 = float(torch.sigmoid(sur(torch.tensor(onehot([s2]), device=DEV))))
                delta_sum[j, AA.index(c2)] += sign*(p2 - p0)
            delta_cnt[j] += 1
    prof = delta_sum / np.clip(delta_cnt[:, None], 1, None)
    return {AA[k]: float(prof[:, k].mean()) for k in range(20)}

top_fav = dict(sorted(ism_scan(np.argsort(-oof)[:60], sign=-1).items(), key=lambda kv: -kv[1]))
bot_gain = dict(sorted(ism_scan(np.argsort(oof)[:40], sign=+1).items(), key=lambda kv: -kv[1]))

out = {"surrogate_r_all46k": r_all, "oof_auroc": float(roc_auc_score(Bh.astype(int), oof)),
       "top60_replacing_AA_lowers_pred (AA favorable for prevalence)": top_fav,
       "bottom40_replacing_AA_raises_pred (AA unfavorable in non-prevalent)": bot_gain}
json.dump(out, open(OUT + "/C_ism_hfc_oof.json", "w"), indent=1)
print(json.dumps(out, indent=1)[:1200])
print("DONE (%.1f min)" % ((time.time()-t0)/60))
