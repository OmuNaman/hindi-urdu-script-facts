"""Numerically checked metrics. Corpus-level and item-level outputs stay separate."""
import numpy as np

def normalize(x):
 x=np.asarray(x,dtype=np.float64)
 return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-12)

def paired_cosine(x,y):return (normalize(x)*normalize(y)).sum(-1)

def linear_cka(x,y):
 x=np.asarray(x,dtype=np.float64);y=np.asarray(y,dtype=np.float64)
 if len(x)!=len(y) or len(x)<3:raise ValueError('CKA needs at least three aligned observations')
 x=x-x.mean(0);y=y-y.mean(0)
 k=x@x.T;l=y@y.T
 den=np.linalg.norm(k)*np.linalg.norm(l)
 return float(np.sum(k*l)/den) if den>1e-20 else float('nan')

def retrieval(x,y):
 s=normalize(x)@normalize(y).T;ids=np.arange(len(x))
 return {'forward':float(np.mean(s.argmax(1)==ids)),'reverse':float(np.mean(s.argmax(0)==ids)),
         'n_candidates':len(x),'chance':1/len(x)}

def jaccard(a,b):
 a=np.asarray(a,dtype=bool);b=np.asarray(b,dtype=bool)
 num=(a&b).sum(-1);den=(a|b).sum(-1)
 return np.divide(num,den,out=np.full(np.shape(num),np.nan,dtype=float),where=den>0)

def lape(probabilities,selection_fraction=.01,activity_quantile=.95):
 """[layer, neuron, language]; matches global kthvalue thresholds of Verma code.
 Stable sorting breaks entropy ties by layer/neuron index. Invalid/empty sets
 stay empty; they do not count as perfect overlap.
 """
 p=np.asarray(probabilities,dtype=np.float64)
 if p.ndim!=3 or not np.isfinite(p).all() or p.min()<0 or p.max()>1:raise ValueError('Invalid activation probabilities')
 s=p.sum(-1,keepdims=True);q=np.divide(p,s,out=np.zeros_like(p),where=s>0)
 entropy=-np.sum(q*np.log(np.maximum(q,1e-30)),-1)
 flat=p.ravel();k=max(1,round(len(flat)*activity_quantile));bar=float(np.partition(flat,k-1)[k-1])
 valid=(p>bar).any(-1);entropy[~valid]=np.inf
 n=max(1,round(entropy.size*selection_fraction))
 selected=np.argsort(entropy.ravel(),kind='stable')[:n]
 selected=selected[np.isfinite(entropy.ravel()[selected])]
 mask=np.zeros(entropy.size,dtype=bool);mask[selected]=True;mask=mask.reshape(entropy.shape)
 return {'sets':mask[...,None]&(p>bar),'entropy':entropy,'threshold':bar,'n_selected':len(selected)}

def bootstrap_mean(x,seed=20260929,n_boot=2000):
 x=np.asarray(x,float);x=x[np.isfinite(x)]
 if not len(x):return [float('nan')]*3
 rng=np.random.default_rng(seed);means=np.array([rng.choice(x,len(x),replace=True).mean() for _ in range(n_boot)])
 return [float(x.mean()),*map(float,np.quantile(means,[.025,.975]))]

def donor_effect(clean,corrupt,patched,epsilon=.05):
 clean=np.asarray(clean);corrupt=np.asarray(corrupt);patched=np.asarray(patched)
 denom=clean-corrupt;valid=denom>epsilon
 ratio=np.divide(patched-corrupt,denom,out=np.full_like(denom,np.nan,dtype=float),where=valid)
 return {'delta':patched-corrupt,'recovery':ratio,'eligible':valid}
