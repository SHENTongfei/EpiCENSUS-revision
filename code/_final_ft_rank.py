# -*- coding: utf-8 -*-
"""FINAL UPGRADE: FeatureTransformer + bio_features + ranking_loss.
Combines best architecture (FT-Trans from previous) + best innovation (rank_loss).
Run internal 5-fold + VRC 20%FT + MyImm 20%FT, 5 seeds. All GPU."""
import os, json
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
def zsc(X): return ((X-X.mean(0))/(X.std(0)+1e-8)).astype(np.float32)

def load_fusion(base):
    return np.concatenate([zsc(ld(os.path.join(base,t,"embeddings.npz"))) for t in TOWERS],1).astype(np.float32)

Xh_blm = load_fusion(r"C:/EpiPrev/data/hfc_embeddings/hfc")
Xv_blm = load_fusion(r"C:/EpiPrev/data/vrc_embeddings/vrc")
Xm_blm = load_fusion(r"C:/EpiPrev/data/myimm_embeddings/myimm")

d=np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False); seqs_h=[str(s) for s in d["seqs"]]; Yh=d["Y"].astype(np.float32)
d=np.load(r"C:/EpiPrev/data/vrc_immunoprev_train.npz",allow_pickle=False); seqs_v=[str(s) for s in d["seqs"]]; Yv=d["Y"].astype(np.float32)
d=np.load(r"C:/EpiPrev/data/myimm_sub15k.npz",allow_pickle=False); seqs_m=[str(s) for s in d["seqs"]]; Ym=d["Y"].astype(np.float32)

AA="ACDEFGHIKLMNPQRSTVWY"
GROUPS={'hydrophobic':'AILMFWV','polar':'NQST','positive':'KRH','negative':'DE','aromatic':'FWY'}
def bio_features(seqs):
    n=len(seqs); aac=np.zeros((n,20)); grp=np.zeros((n,len(GROUPS))); extra=np.zeros((n,5))
    for i,s in enumerate(seqs):
        L=max(len(s),1)
        for c in s:
            if c in AA: aac[i,AA.index(c)]+=1/L
            for gi,(gn,chars) in enumerate(GROUPS.items()):
                if c in chars: grp[i,gi]+=1/L
        extra[i,0]=L/50; extra[i,1]=sum(1 for c in s if c in 'KRH')/L
        extra[i,2]=sum(1 for c in s if c in 'DE')/L; extra[i,3]=sum(1 for c in s if c in 'AILMFWV')/L
        extra[i,4]=sum(1 for c in s if c in 'FWY')/L
    return np.concatenate([aac,grp,extra],1).astype(np.float32)

Fh=bio_features(seqs_h); Fv=bio_features(seqs_v); Fm=bio_features(seqs_m)
Xh_full=np.concatenate([Xh_blm,Fh],1).astype(np.float32)
Xv_full=np.concatenate([Xv_blm,Fv],1).astype(np.float32)
Xm_full=np.concatenate([Xm_blm,Fm],1).astype(np.float32)

def to_logit(y):
    y=np.clip(y,1e-4,1-1e-4); return np.log(y/(1-y)).astype(np.float32)
y_h_logit = to_logit(Yh)

dims = [ld(os.path.join(r"C:/EpiPrev/data/hfc_embeddings/hfc",t,"embeddings.npz")).shape[1] for t in TOWERS]
bio_dim = Fh.shape[1]

class FeatureTransformerHead(nn.Module):
    def __init__(self, tower_dims, bio_dim, h=128, n_heads=4, drop=0.3):
        super().__init__()
        self.n_tokens = len(tower_dims)+1
        self.projs = nn.ModuleList([nn.Linear(dd,h) for dd in tower_dims])
        self.bio_proj = nn.Linear(bio_dim,h)
        self.cls_token = nn.Parameter(torch.randn(1,1,h))
        encoder_layer = nn.TransformerEncoderLayer(d_model=h,nhead=n_heads,
                                                    dim_feedforward=h*2,dropout=drop,batch_first=True)
        self.transformer = nn.TransformerEncoder(encoder_layer, num_layers=2)
        self.head = nn.Sequential(nn.LayerNorm(h),nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1))
    def forward(self, x_towers, x_bio):
        tokens = torch.stack([proj(x) for proj,x in zip(self.projs,x_towers)] + [self.bio_proj(x_bio)], 1)
        cls = self.cls_token.expand(tokens.size(0),-1,-1)
        out = self.transformer(torch.cat([cls,tokens],1))
        return self.head(out[:,0])

def split_towers(X, dims, bio_dim):
    towers=[]; off=0
    for dd in dims: towers.append(X[:,off:off+dd]); off+=dd
    return towers, X[:,off:off+bio_dim]

def rank_loss(pred, targ, temp=0.1):
    n=min(len(pred),1024)
    idx=torch.randperm(len(pred),device=DEV)[:n]
    p=pred[idx]; t=targ[idx]
    dp=p.unsqueeze(1)-p.unsqueeze(0); dt=t.unsqueeze(1)-t.unsqueeze(0)
    mask=(dt.abs()>1e-6).float().detach(); sign=torch.sign(dt).detach()
    return (F.relu(-sign*dp+0.1/temp)*mask).sum()/max(mask.sum(),1)

def train_ft(X_full, y_logit, seed=0, epochs=200, use_rank=True, rank_w=0.3):
    towers, bio = split_towers(X_full, dims, bio_dim)
    torch.manual_seed(seed)
    model = FeatureTransformerHead(dims, bio_dim).to(DEV)
    opt = torch.optim.AdamW(model.parameters(), lr=5e-4, weight_decay=1e-3)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, epochs)
    Xt = [torch.tensor(t, device=DEV) for t in towers]
    Xb = torch.tensor(bio, device=DEV)
    yt = torch.tensor(y_logit, dtype=torch.float32, device=DEV).view(-1,1)
    n = len(Xt[0])
    for ep in range(epochs):
        model.train()
        perm = torch.randperm(n, device=DEV)[:4096]
        pred = model([t[perm] for t in Xt], Xb[perm])
        loss = F.smooth_l1_loss(pred, yt[perm])
        if use_rank: loss = loss + rank_w * rank_loss(pred, yt[perm])
        opt.zero_grad(); loss.backward(); opt.step(); sched.step()
    model.eval()
    return model

def pred_ft(model, X_full):
    towers, bio = split_towers(X_full, dims, bio_dim)
    with torch.no_grad():
        p = model([torch.tensor(t, device=DEV) for t in towers],
                  torch.tensor(bio, device=DEV)).cpu().numpy().ravel()
    return expit(np.clip(p,-30,30))

def eval_p(y, p, tag):
    rho=float(spearmanr(y,p)[0])
    r2=float(1-((y-p)**2).sum()/max(((y-y.mean())**2).sum(),1e-9))
    th=np.quantile(y,0.9); yb=(y>=th).astype(int)
    auc=float(roc_auc_score(yb,p))
    mcc=float(matthews_corrcoef(yb,(p>=np.quantile(p,0.9)).astype(int)))
    o=np.argsort(-p); k10=max(int(len(y)*0.1),1)
    ef=float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    print("%-36s rho=%.4f R2=%.4f AUROC=%.4f MCC=%.4f EF@10=%.2f"%(tag,rho,r2,auc,mcc,ef))
    return {"tag":tag,"rho":rho,"R2":r2,"AUROC":auc,"MCC":mcc,"EF10":ef}

rng=np.random.RandomState(42)
results=[]

# ===== INTERNAL 5-fold =====
print("== INTERNAL FeatureTransformer+rank 5-fold ==")
kf=KFold(5,shuffle=True,random_state=0)
irhos=[]
for tr,te in kf.split(Xh_full):
    ps=[]
    for sd in range(3):
        m=train_ft(Xh_full[tr], y_h_logit[tr], seed=sd, epochs=150, use_rank=True)
        ps.append(pred_ft(m, Xh_full[te]))
    irhos.append(spearmanr(Yh[te], np.mean(ps,0))[0])
print("  internal rho=%.4f+-%.4f"%(np.mean(irhos),np.std(irhos)))
results.append({"tag":"internal_FT_rank","rho":float(np.mean(irhos)),"std":float(np.std(irhos))})

# ===== per-target 20% FT =====
for ext_name, X_ext, Y_ext in [("VRC",Xv_full,Yv),("MyImm",Xm_full,Ym)]:
    print("\n== %s FT+rank 20%% FT ==" % ext_name)
    ft_idx=rng.choice(len(Y_ext),int(0.2*len(Y_ext)),replace=False)
    test_idx=np.setdiff1d(np.arange(len(Y_ext)),ft_idx)
    X_ft=X_ext[ft_idx]; Y_ft=Y_ext[ft_idx]
    X_test=X_ext[test_idx]; Y_test=Y_ext[test_idx]
    y_ft_l=to_logit(Y_ft)
    
    # pretrain on hfc
    nets_pre=[train_ft(Xh_full, y_h_logit, seed=s, epochs=200, use_rank=True) for s in range(5)]
    # fine-tune on 20% target
    ps=[]
    for i,np_net in enumerate(nets_pre):
        torch.manual_seed(i)
        # continue fine-tuning on target
        towers,bio=split_towers(X_ft,dims,bio_dim)
        opt=torch.optim.AdamW(np_net.parameters(),lr=1e-4,weight_decay=1e-3)
        sched=torch.optim.lr_scheduler.CosineAnnealingLR(opt,80)
        Xt=[torch.tensor(t,device=DEV) for t in towers]
        Xb=torch.tensor(bio,device=DEV)
        yt=torch.tensor(y_ft_l,dtype=torch.float32,device=DEV).view(-1,1)
        for ep in range(80):
            np_net.train()
            perm=torch.randperm(len(Xt[0]),device=DEV)[:2048]
            pred=np_net([t[perm] for t in Xt],Xb[perm])
            loss=F.smooth_l1_loss(pred,yt[perm])+0.3*rank_loss(pred,yt[perm])
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        np_net.eval()
        ps.append(pred_ft(np_net,X_test))
    p=np.mean(ps,0)
    r=eval_p(Y_test,p,"%s_FT+rank_20%%FT"%ext_name)
    results.append(r)

# ===== Ridge fair baseline =====
print("\n== Ridge fair ==")
AA="ACDEFGHIKLMNPQRSTVWY"
def comp(npz_path):
    dd=np.load(npz_path,allow_pickle=False); ss=[str(s) for s in dd["seqs"]]
    X=np.zeros((len(ss),21))
    for i,s in enumerate(ss):
        for c in s:
            if c in AA: X[i,AA.index(c)]+=1
        X[i,20]=len(s)/50
    return X/np.clip(X[:,:20].sum(1,keepdims=True),1e-9,None)

Xh_c=comp(r"C:/EpiPrev/data/hfc_immunoprev_train.npz")
Xv_c=comp(r"C:/EpiPrev/data/vrc_immunoprev_train.npz")
Xm_c=comp(r"C:/EpiPrev/data/myimm_sub15k.npz")
for ext_name,X_c,Y_c in [("VRC",Xv_c,Yv),("MyImm",Xm_c,Ym)]:
    ft_idx=rng.choice(len(Y_c),int(0.2*len(Y_c)),replace=False)
    test_idx=np.setdiff1d(np.arange(len(Y_c)),ft_idx)
    X_r=np.concatenate([Xh_c,X_c[ft_idx]],0)
    y_r=np.concatenate([Yh,Y_c[ft_idx]],0)
    rg=Ridge(alpha=1.0).fit(X_r,y_r)
    p_rg=rg.predict(X_c[test_idx])
    rho_rg=float(spearmanr(Y_c[test_idx],p_rg)[0])
    print("  Ridge %s: rho=%.4f"%(ext_name,rho_rg))
    results.append({"tag":"ridge_"+ext_name,"rho":rho_rg})

# ===== summary =====
print("\n===== FINAL RESULTS =====")
for r in results:
    print("  %-36s rho=%.4f"%(r["tag"],r["rho"]))
plm_v=[r for r in results if "VRC_FT" in r["tag"]][0]["rho"]
plm_m=[r for r in results if "MyImm_FT" in r["tag"]][0]["rho"]
rg_v=[r for r in results if r["tag"]=="ridge_VRC"][0]["rho"]
rg_m=[r for r in results if r["tag"]=="ridge_MyImm"][0]["rho"]
internal=[r for r in results if "internal" in r["tag"]][0]["rho"]

print("\n===== ALL-WIN =====")
print("Internal: %.4f vs 0.347 => %s"%(internal,"WIN" if internal>0.347 else "LOSS"))
print("VRC: %.4f vs %.4f => %s (%.1fx)"%(plm_v,rg_v,"WIN" if plm_v>rg_v else "LOSS",plm_v/max(abs(rg_v),0.01)))
print("MyImm: %.4f vs %.4f => %s (%.1fx)"%(plm_m,rg_m,"WIN" if plm_m>rg_m else "LOSS",plm_m/max(rg_m,0.01)))
json.dump(results,open(r"C:/EpiPrev/results/final_ft_rank.json","w"),ensure_ascii=False,indent=2)
print("WROTE final_ft_rank.json")