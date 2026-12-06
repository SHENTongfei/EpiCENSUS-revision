# -*- coding: utf-8 -*-
"""Artistic fusion + loss innovation: 5-tower concat (z-scored) + logit target
+ 3-seed ensemble, 5-fold CV. Full metric suite vs Ridge."""
import os
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn
DEV = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("device:", DEV)

EMB=r"C:/EpiPrev/data/hfc_embeddings/hfc"
TOWERS=["prot_t5_xl","esm2_650M","esm2_150M","esm2_35M","ankh_base"]
d=np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False)
Y=d["Y"].astype(np.float32); seqs=[str(s) for s in d["seqs"]]
n=len(Y)

def zsc(X):
    return (X - X.mean(0)) / (X.std(0) + 1e-8)

# fusion: concat z-scored towers
feats=[]
for t in TOWERS:
    X=np.asarray(np.load(os.path.join(EMB,t,"embeddings.npz"),allow_pickle=False)["arr"],dtype=np.float32)
    feats.append(zsc(X))
Xf=np.concatenate(feats,1).astype(np.float32)
print("fusion dim=",Xf.shape)

def run(X, tag, transform="logit", seeds=(0,1,2), epochs=200, h=192, lr=6e-4):
    kf=KFold(5,shuffle=True,random_state=0)
    pred=np.zeros(n)
    for tr,te in kf.split(X):
        ytr=Y[tr]
        if transform=="logit":
            ytr=np.clip(ytr,1e-4,1-1e-4); ytr=np.log(ytr/(1-ytr)).astype(np.float32)
        ps=[]
        for sd in seeds:
            torch.manual_seed(sd)
            net=nn.Sequential(nn.Linear(X.shape[1],h),nn.ReLU(),nn.Dropout(0.25),nn.Linear(h,64),nn.ReLU(),nn.Linear(64,1)).to(DEV)
            opt=torch.optim.Adam(net.parameters(),lr=lr,weight_decay=1e-5)
            Xt=torch.tensor(X[tr],device=DEV); yy=torch.tensor(ytr,dtype=torch.float32,device=DEV).view(-1,1)
            L=nn.SmoothL1Loss()
            for _ in range(epochs):
                opt.zero_grad(); L(net(Xt),yy).backward(); opt.step()
            net.eval()
            with torch.no_grad(): ps.append(net(torch.tensor(X[te],device=DEV)).cpu().numpy().ravel())
        p=np.mean(ps,0)
        if transform=="logit": p=expit(np.clip(p,-30,30))
        pred[te]=p
    m={}
    m["rho"]=float(spearmanr(Y,pred)[0])
    m["R2"]=float(1-((Y-pred)**2).sum()/max(((Y-Y.mean())**2).sum(),1e-9))
    th=np.quantile(Y,0.90); yb=(Y>=th).astype(int)
    m["AUROC_top10"]=float(roc_auc_score(yb,pred))
    m["MCC_top10"]=float(matthews_corrcoef(yb,(pred>=np.quantile(pred,0.90)).astype(int)))
    o=np.argsort(-pred); k10=max(int(n*0.10),1)
    m["EF@10"]=float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    m["EA+0.05"]=float((np.abs(Y-pred)<=0.05).mean())
    print("%-26s rho=%.3f R2=%.3f AUROC_top10=%.3f MCC=%.3f EF@10=%.2f EA+0.05=%.3f"
          %(tag,m["rho"],m["R2"],m["AUROC_top10"],m["MCC_top10"],m["EF@10"],m["EA+0.05"]))
    return m

run(Xf, "FUSION5+logit+3seed")
run(Xf, "FUSION5 raw-Y", transform=None)
# single best tower for comparison
Xt=zsc(np.asarray(np.load(os.path.join(EMB,"prot_t5_xl","embeddings.npz"),allow_pickle=False)["arr"],dtype=np.float32))
run(Xt, "prot_t5_xl+logit+3seed")