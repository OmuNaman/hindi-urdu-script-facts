"""Small Python 3 inference adapter for ltrc/python-hutrans (MIT).

Uses the original published coefficients and features; vectorized Viterbi is
equivalent to the published decoder. Outputs are machine-generated, unreviewed.
The legacy model artifacts contain pickled numpy/scipy/custom encoder objects.
Load only the audited pinned upstream release, never arbitrary user artifacts.
"""
from pathlib import Path
import gzip,sys,re
import numpy as np
from wxconv import WXC

ROOT=Path(__file__).resolve().parents[1]/'references/hutrans/hutrans'
sys.path.insert(0,str(ROOT/'_utils'))

def decode(score,transition,initial,final):
 score=score.copy();back=np.zeros(score.shape,dtype=int);score[0]+=initial
 for i in range(1,len(score)):
  v=score[i-1,:,None]+transition
  back[i]=v.argmax(0);score[i]+=v.max(0)
 path=np.zeros(len(score),dtype=int);path[-1]=(score[-1]+final).argmax()
 for i in range(len(path)-2,-1,-1):path[i]=back[i+1,path[i+1]]
 return path

class Transliterator:
 def __init__(self,lang):
  self.lang=lang;prefix='hu' if lang=='hi' else 'uh';self.cache={}
  def load(s):
   with gzip.open(ROOT/'models'/f'{prefix}_{s}.npy.gz','rb') as f:
    return np.load(f,allow_pickle=True,encoding='latin1')
  self.coef=load('coef')[0];self.classes=load('classes')[0];self.vec=load('sparse-vec')[0]
  self.init=load('intercept_init');self.trans=load('intercept_trans');self.final=load('intercept_final')
  self.wx=WXC(order='utf2wx' if lang=='hi' else 'wx2utf',lang='hin',rmask=False)
  self.canonical={}
  for line in (ROOT/'mapping/urdu_urdu.map').read_text(encoding='utf-8').splitlines():
   a,b=line.split();self.canonical[ord(a)]=b

 def word(self,w):
  if w in self.cache:return self.cache[w]
  if self.lang=='hi':
   w0=self.wx.convert(w);units=' '.join(w0).replace(' a','a').replace(' Z','Z').split()
  else:
   w0=w.translate(self.canonical);w0=re.sub('[\u064e\u064f\u0650\u0652]','',w0)
   units=' '.join(w0).replace(' \u06be','\u06be').split()
   units=[s.encode('utf-8').decode('latin1') for s in units]
  ctx=['_']*4+units+['_']*4;features=[]
  for i in range(4,len(ctx)-4):
   u=ctx[i-4:i+5];features.append(u+['|'.join(u[j:j+n]) for n in (2,3,4) for j in range(len(u)-n+1)])
  if not features:return w
  features=[[f.encode('latin1') for f in row] for row in features]
  scores=self.vec.transform(features).dot(self.coef.T).toarray()
  y=''.join(c.decode('latin1') if isinstance(c,bytes) else c for c in (self.classes[i] for i in decode(scores,self.trans,self.init,self.final))).replace('_','')
  result=y.encode('latin1').decode('utf-8') if self.lang=='hi' else self.wx.convert(y)
  self.cache[w]=result;return result

 def convert(self,text):
  pattern=r'[\u0900-\u097f]+' if self.lang=='hi' else r'[\u0621-\u063a\u0641-\u064a\u0674-\u06d3\u064e-\u0652]+'
  return re.sub(pattern,lambda m:self.word(m.group()),text)

if __name__=='__main__':
 for lang,s in [('hi','भारत की राजधानी नई दिल्ली है'),('ur','پاکستان کا دارالحکومت اسلام آباد ہے')]:
  tr=Transliterator(lang);print(lang,s,'=>',tr.convert(s))
