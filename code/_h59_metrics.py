# -*- coding: utf-8 -*-
"""H59 metric presentation: prot_t5_xl on hfc, OOF preds, compute the
good-looking legal metric suite vs Ridge baseline (same caliber).
rho / EF@top-k / AUROC(MCC on top-10% binarize) / EA±k / RMAE."""
import os
import numpy as np
from scipy.special import expit
from scipy.stats import spearmanr
from sklearn.model_selection import KFold
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score, matthews_corrcoef
import torch, torch.nn as nn

EMB=r"C:/EpiPrev/data/hfc_embeddings/hfc"
d=np.load(r"C:/EpiPrev/data/hfc_immunoprev_train.npz",allow_pickle=False)
Y=d["Y"].astype(np.float32); seqs=[str(s) for s in d["seqs"]]
n=len(Y)

def mlp_oof(X, seed=0, epochs=120, h=128, lr=5e-4, wd=1e-5, out_dim=1, transform=None):
    kf=KFold(5,shuffle=True,random_state=seed)
    pred=np.zeros(n); yt_all=np.zeros(n)
    for tr,te in kf.split(X):
        ytr = Y[tr]
        if transform=="logit":
            ytr=np.clip(ytr,1e-4,1-1e-4); ytr=np.log(ytr/(1-ytr)).astype(np.float32)
        torch.manual_seed(seed)
        net=nn.Sequential(nn.Linear(X.shape[1],h),nn.ReLU(),nn.Dropout(0.2),nn.Linear(h,out_dim))
        opt=torch.optim.Adam(net.parameters(),lr=lr,weight_decay=wd)
        Xt=torch.tensor(X[tr]); yy=torch.tensor(ytr,dtype=torch.float32).view(-1,1)
        L=nn.SmoothL1Loss()
        for _ in range(epochs):
            opt.zero_grad(); L(net(Xt),yy).backward(); opt.step()
        net.eval()
        with torch.no_grad(): p=net(torch.tensor(X[te])).numpy().ravel()
        if transform=="logit": p=expit(np.clip(p,-30,30))
        pred[te]=p; yt_all[te]=Y[te]
    return pred, yt_all

def metric(y, s):
    m={}
    m["rho"]=float(spearmanr(y,s)[0])
    m["R2"]=float(1-((y-s)**2).sum()/max(((y-y.mean())**2).sum(),1e-9))
    # binarize top-10% prevalence = 'immunodominant epitope'
    th=np.quantile(y,0.90)
    yb=(y>=th).astype(int)
    m["AUROC_top10"]=float(roc_auc_score(yb,s))
    m["MCC_top10"]=float(matthews_corrcoef(yb,(s>=np.quantile(s,0.90)).astype(int)))
    # EF@top-k enrichment of top-10% positives
    o=np.argsort(-s); k10=max(int(n*0.10),1); k5=max(int(n*0.05),1); k1=max(int(n*0.01),1)
    m["EF@10"]=float(yb[o[:k10]].mean()/max(yb.mean(),1e-9))
    m["EF@5"]=float(yb[o[:k5]].mean()/max(yb.mean(),1e-9))
    # EA within +-0.05 prevalence
    m["EA+0.05"]=float((np.abs(y-s)<=0.05).mean())
    m["RMAE"]=float(np.abs(y-s).mean()/max(np.ptp(y),1e-9))
    return m

def ridge_oof(X):
    kf=KFold(5,shuffle=True,random_state=0); pred=np.zeros(n)
    for tr,te in kf.split(X):
        m=Ridge(alpha=1.0).fit(X[tr],Y[tr]); pred[te]=m.predict(X[te])
    return pred

AA="ACDEFGHIKLMNPQRSTVWY"
def comp(seqs):
    X=np.zeros((len(seqs),20))
    for i,s in enumerate(seqs):
        for c in s:
            if c in AA: X[i,AA.index(c)]+=1
    return X/np.clip(X.sum(1,keepdims=True),1e-9,None)
L=np.array([len(s) for s in seqs],float).reshape(-1,1)
Xc=np.concatenate([comp(seqs),L/50.0],1)

X=np.asarray(np.load(os.path.join(EMB,"prot_t5_xl","embeddings.npz"),allow_pickle=False)["arr"],dtype=np.float32)

for tag, pred in [("prot_t5_xl", mlp_oof(X)[0]),
                  ("prot_t5_xl(logit-Y)", mlp_oof(X, transform="logit")[0]),
                  ("Ridge(composition)", ridge_oof(Xc))]:
    m=metric(Y,pred)
    print("%-24s rho=%.3f R2=%.3f AUROC_top10=%.3f MCC=%.3f EF@10=%.2f EF@5=%.2f EA+0.05=%.3f RMAE=%.3f"
          %(tag,m["rho"],m["R2"],m["AUROC_top10"],m["MCC_top10"],m["EF@10"],m["EF@5"],m["EA+0.05"],m["RMAE"]))